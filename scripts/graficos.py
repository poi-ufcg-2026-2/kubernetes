#!/usr/bin/env python3
"""Gráficos e resumo de um cenário de teste (saída do k6 + coleta do cluster).

Uso:
  python3 graficos.py <pasta_resultados> <app> <cenario>
  ex.: python3 scripts/graficos.py resultados memory-bound hpa-a

Calibração (informe o mesmo CAL_MAX usado no k6):
  python3 scripts/graficos.py resultados memory-bound calibracao 150
  Gera o gráfico e <pasta>/<app>-calibracao.degraus.csv (um resumo por degrau de 1 min).

Lê:
  <pasta>/<app>-<cenario>.k6.csv      (saída --out csv do k6)
  <pasta>/<app>-<cenario>.coleta.csv  (saída de coletar-metricas.sh)
Gera:
  <pasta>/<app>-<cenario>.png         (série temporal: vazão, latência, erros, réplicas, CPU, memória)
  <pasta>/resumo.csv                  (uma linha por app/cenário/fase; atualizada a cada execução)
  <pasta>/<app>-comparacao.png        (p95 e erros por fase, todos os cenários já processados)

Requer pandas e matplotlib (pip install pandas matplotlib).
"""
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

# Patamares do teste (segundos desde o início), sem as rampas. Igual a FASES em carga.js.
FASES = [("baixa", 60, 240), ("media", 300, 480), ("alta", 540, 780), ("volta", 840, 1140)]
CENARIOS = ["baseline", "hpa-a", "hpa-b", "vpa-a", "vpa-b"]  # ordem fixa das cores
CORES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
AZUL, TEXTO, TEXTO2 = "#257de0", "#191919", "#666666"
JANELA = 10  # s, agregação da série temporal


def ler_k6(caminho):
    df = pd.read_csv(caminho, usecols=["metric_name", "timestamp", "metric_value"])
    df = df[df.metric_name.isin(["http_req_duration", "http_req_failed"])]
    t0 = df.timestamp.min()
    df["t"] = df.timestamp - t0
    dur = df[df.metric_name == "http_req_duration"][["t", "metric_value"]]
    fal = df[df.metric_name == "http_req_failed"][["t", "metric_value"]]
    return t0, dur, fal


def serie_k6(dur, fal):
    b = (dur.t // JANELA) * JANELA
    s = dur.groupby(b).metric_value.agg(rps="size", p95=lambda x: x.quantile(0.95))
    s["rps"] = s["rps"] / JANELA
    s["erro_pct"] = fal.groupby((fal.t // JANELA) * JANELA).metric_value.mean() * 100
    return s


def ler_coleta(caminho, t0):
    c = pd.read_csv(caminho)
    c["t"] = c.timestamp - t0
    return c[(c.t >= 0) & (c.t <= FASES[-1][2] + 60)]


def num(x, casas=1):
    """Arredonda, devolvendo vazio quando não há dados (NaN)."""
    return None if pd.isna(x) else round(float(x), casas)


def resumo_degraus(app, cal_max, dur, fal, col):
    """Calibração: degraus de 60 s (10 s de rampa + 50 s de patamar); usa só os patamares."""
    linhas = []
    for i in range(1, 11):
        ini, fim = 60 * (i - 1) + 10, 60 * i
        d = dur[(dur.t >= ini) & (dur.t < fim)].metric_value
        f = fal[(fal.t >= ini) & (fal.t < fim)].metric_value
        c = col[(col.t >= ini) & (col.t < fim)]
        linhas.append({
            "app": app, "degrau": i,
            "taxa_oferecida_rps": round(cal_max * i / 10),
            "vazao_rps": num(len(d) / (fim - ini)),
            "lat_p50_ms": num(d.quantile(0.5)),
            "lat_p95_ms": num(d.quantile(0.95)),
            "erro_pct": num(f.mean() * 100, 2),
            "cpu_m_media": num(c.cpu_m.mean(), 0),
            "mem_mi_media": num(c.mem_mi.mean(), 0),
        })
    return pd.DataFrame(linhas)


def resumo_fases(app, cenario, dur, fal, col):
    linhas = []
    for nome, ini, fim in FASES:
        d = dur[(dur.t >= ini) & (dur.t < fim)].metric_value
        f = fal[(fal.t >= ini) & (fal.t < fim)].metric_value
        c = col[(col.t >= ini) & (col.t < fim)]
        linhas.append({
            "app": app, "cenario": cenario, "fase": nome,
            "vazao_rps": num(len(d) / (fim - ini)),
            "lat_media_ms": num(d.mean()),
            "lat_p95_ms": num(d.quantile(0.95)),
            "lat_p99_ms": num(d.quantile(0.99)),
            "erro_pct": num(f.mean() * 100, 2),
            "replicas_media": num(c.replicas_prontas.mean(), 2),
            "replicas_max": int(c.replicas_prontas.max()) if len(c) else None,
            "cpu_m_media": num(c.cpu_m.mean(), 0),
            "mem_mi_media": num(c.mem_mi.mean(), 0),
            "cpu_request_fim": c.cpu_request.iloc[-1] if len(c) else None,
            "mem_request_fim": c.mem_request.iloc[-1] if len(c) else None,
        })
    return pd.DataFrame(linhas)


def estilo(ax, titulo, unidade, faixas=True):
    ax.set_title(titulo, loc="left", fontsize=10, color=TEXTO)
    ax.set_ylabel(unidade, color=TEXTO2, fontsize=9)
    ax.grid(axis="y", color="#e6e6e6", linewidth=0.8)
    ax.set_axisbelow(True)
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    for lado in ("left", "bottom"):
        ax.spines[lado].set_color("#cccccc")
    ax.tick_params(colors=TEXTO2, labelsize=8)
    for nome, ini, fim in (FASES if faixas else []):
        ax.axvspan(ini / 60, fim / 60, color="#f2f2f2", zorder=0)


def grafico_cenario(app, cenario, s, col, saida, faixas=True):
    paineis = [
        ("Vazão atendida", "req/s", s.index, s.rps),
        ("Latência p95", "ms", s.index, s.p95),
        ("Erros", "%", s.index, s.erro_pct.fillna(0)),
        ("Réplicas prontas", "pods", col.t, col.replicas_prontas),
        ("CPU total dos pods", "milicores", col.t, col.cpu_m),
        ("Memória total dos pods", "MiB", col.t, col.mem_mi),
    ]
    fig, axs = plt.subplots(3, 2, figsize=(11, 8), sharex=True)
    for ax, (titulo, unidade, x, y) in zip(axs.flat, paineis):
        estilo(ax, titulo, unidade, faixas)
        if titulo == "Réplicas prontas":
            ax.step(x / 60, y, where="post", color=AZUL, linewidth=2)
            ax.yaxis.get_major_locator().set_params(integer=True)
        else:
            ax.plot(x / 60, y, color=AZUL, linewidth=2)
        ax.set_ylim(bottom=0)
    legenda = ("faixas cinza: patamares baixa, média, alta, volta" if faixas
               else "degraus de 1 min, de CAL_MAX/10 até CAL_MAX")
    for ax in axs[-1]:
        ax.set_xlabel(f"tempo (min)  —  {legenda}", color=TEXTO2, fontsize=8)
    fig.suptitle(f"{app} — {cenario}", x=0.01, ha="left", fontsize=12, color=TEXTO)
    fig.tight_layout()
    fig.savefig(saida, dpi=150)
    plt.close(fig)


def grafico_comparacao(resumo, app, saida):
    r = resumo[resumo.app == app]
    cens = [c for c in CENARIOS if c in set(r.cenario)] + sorted(set(r.cenario) - set(CENARIOS))
    fases = [f[0] for f in FASES]
    fig, axs = plt.subplots(1, 3, figsize=(13, 4))
    largura = 0.8 / max(len(cens), 1)
    for ax, (col, titulo, unidade) in zip(axs, [("lat_p95_ms", "Latência p95", "ms"),
                                                ("erro_pct", "Erros", "%"),
                                                ("replicas_media", "Réplicas (média)", "pods")]):
        estilo(ax, titulo, unidade, faixas=False)
        for i, c in enumerate(cens):
            v = r[r.cenario == c].set_index("fase").reindex(fases)[col]
            x = [j + (i - (len(cens) - 1) / 2) * largura for j in range(len(fases))]
            cor = CORES[CENARIOS.index(c)] if c in CENARIOS else "#888888"
            ax.bar(x, v, width=largura * 0.9, color=cor, label=c)
        ax.set_xticks(range(len(fases)), fases)
        ax.set_ylim(bottom=0)
    axs[0].legend(frameon=False, fontsize=8)
    fig.suptitle(f"{app} — comparação dos cenários por fase", x=0.01, ha="left", fontsize=12, color=TEXTO)
    fig.tight_layout()
    fig.savefig(saida, dpi=150)
    plt.close(fig)


def main():
    if len(sys.argv) not in (4, 5):
        sys.exit(__doc__)
    pasta, app, cenario = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
    t0, dur, fal = ler_k6(pasta / f"{app}-{cenario}.k6.csv")
    col = ler_coleta(pasta / f"{app}-{cenario}.coleta.csv", t0)
    calibracao = cenario.startswith("calibracao")

    grafico_cenario(app, cenario, serie_k6(dur, fal), col, pasta / f"{app}-{cenario}.png",
                    faixas=not calibracao)

    if calibracao:
        if len(sys.argv) != 5:
            sys.exit("Na calibração, informe o CAL_MAX usado no k6, ex.: ... calibracao 150")
        degraus = resumo_degraus(app, float(sys.argv[4]), dur, fal, col)
        degraus.to_csv(pasta / f"{app}-{cenario}.degraus.csv", index=False)
        print(degraus.to_string(index=False))
        return

    novo = resumo_fases(app, cenario, dur, fal, col)
    arq = pasta / "resumo.csv"
    if arq.exists():
        antigo = pd.read_csv(arq)
        antigo = antigo[~((antigo.app == app) & (antigo.cenario == cenario))]
        novo = pd.concat([antigo, novo], ignore_index=True)
    novo.to_csv(arq, index=False)
    grafico_comparacao(novo, app, pasta / f"{app}-comparacao.png")
    print(novo[(novo.app == app) & (novo.cenario == cenario)].to_string(index=False))


if __name__ == "__main__":
    main()
