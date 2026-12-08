# Decisões dos testes de carga (Atividade 5.2)

Cada aplicação registra aqui o resultado da calibração e o SLO adotado. Esses valores
definem a carga dos 5 cenários (`-e RPS=...`) e o critério de avaliação das políticas.

## memory-bound (RAMdex)

**Calibração** (1 pod, sem HPA/VPA, `CAL_MAX=150`, 08/12/2026): `memory-bound-calibracao.png`
e `memory-bound-calibracao.degraus.csv`.

| Degrau (req/s) | Vazão (req/s) | p50 (ms) | p95 (ms) | Erros | CPU (m) |
|---:|---:|---:|---:|---:|---:|
| 15 | 15,0 | 24,3 | 42,2 | 0% | 8 |
| 30 | 30,0 | 23,3 | 41,9 | 0% | 169 |
| 45 | 45,0 | 22,6 | 41,7 | 0% | 296 |
| 60 | 60,0 | 23,1 | 49,7 | 0% | 425 |
| 75 | 75,0 | 25,0 | 71,5 | 0% | 542 |
| **90** | **90,0** | **28,2** | **97,0** | **0%** | **616** |
| 105 | 104,8 | 33,1 | 378,6 | 0% | 726 |
| 120 | 119,2 | 92,1 | 724,8 | 0% | 831 |
| 135 | 136,4 | 378,2 | 804,9 | 0% | 914 |
| 150 | 139,5 | 1624,5 | 2548,0 | 0% | 958 |

**RPS de saturação: 90 req/s.** É o maior degrau em que a p95 fica abaixo de 100 ms; em
105 req/s ela quase quadruplica (379 ms), sinal de formação de fila. Em 150 req/s a vazão
para em ~140 req/s com a CPU perto do limite de 1 vCPU. A latência dispara com a CPU entre
~62% e 73% do limite, antes da utilização máxima, como prevê a teoria de filas.

**SLO:** latência p95 < 200 ms e taxa de erros < 1%, avaliados em cada fase do teste.

**Carga dos cenários** (`RPS=90`): baixa 27 req/s, média 63 req/s, alta 117 req/s,
volta 27 req/s.

## cpu-bound

_A preencher pela Rayanne: CAL_MAX usado, tabela da calibração, RPS de saturação e SLO._

## io-bound

_A preencher pela Márcia: CAL_MAX usado, tabela da calibração, RPS de saturação e SLO._
