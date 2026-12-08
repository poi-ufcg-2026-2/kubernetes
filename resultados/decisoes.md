# Decisões dos testes de carga (Atividade 5.2)

Cada aplicação registra aqui o resultado da calibração e o SLO adotado. Esses valores
definem a carga dos 5 cenários (`-e RPS=...`) e o critério de avaliação das políticas.

## memory-bound (RAMdex)

Foram feitas duas calibrações (1 pod, sem HPA/VPA), ambas em 08/12/2026. A segunda foi
necessária porque o primeiro baseline, com `RPS=90`, não violou o SLO na fase alta (117 req/s:
p95 de 39 ms), embora a 1ª calibração indicasse p95 de 725 ms em 120 req/s.

**1ª calibração** (`CAL_MAX=150`; `memory-bound-calibracao.png` e `.degraus.csv`):

| Degrau (req/s) | Vazão (req/s) | p50 (ms) | p95 (ms) | Erros | CPU (m) |
|---:|---:|---:|---:|---:|---:|
| 15 | 15,0 | 24,3 | 42,2 | 0% | 8 |
| 30 | 30,0 | 23,3 | 41,9 | 0% | 169 |
| 45 | 45,0 | 22,6 | 41,7 | 0% | 296 |
| 60 | 60,0 | 23,1 | 49,7 | 0% | 425 |
| 75 | 75,0 | 25,0 | 71,5 | 0% | 542 |
| 90 | 90,0 | 28,2 | 97,0 | 0% | 616 |
| 105 | 104,8 | 33,1 | 378,6 | 0% | 726 |
| 120 | 119,2 | 92,1 | 724,8 | 0% | 831 |
| 135 | 136,4 | 378,2 | 804,9 | 0% | 914 |
| 150 | 139,5 | 1624,5 | 2548,0 | 0% | 958 |

**2ª calibração** (`CAL_MAX=250`; `memory-bound-calibracao2.png` e `.degraus.csv`). Durante
ela, `kubectl top` mostrou a cpu-bound e a io-bound ociosas (2–3m de CPU):

| Degrau (req/s) | Vazão (req/s) | p50 (ms) | p95 (ms) | Erros | CPU (m) |
|---:|---:|---:|---:|---:|---:|
| 25 | 25,0 | 24,0 | 43,2 | 0% | 106 |
| 50 | 50,0 | 22,7 | 50,7 | 0% | 259 |
| 75 | 75,0 | 22,8 | 61,9 | 0% | 402 |
| **100** | **100,0** | **22,9** | **91,8** | **0%** | **583** |
| 125 | 124,1 | 34,2 | 468,6 | 0% | 704 |
| 150 | 139,3 | 2122,2 | 2922,2 | 0% | 812 |
| 175 | 140,8 | 5906,2 | 7496,4 | 0% | 952 |
| 200 | 145,0 | 6863,9 | 7832,9 | 0% | 1000 |
| 225 | 147,5 | 6711,4 | 7615,9 | 0% | 1001 |
| 250 | 146,9 | 6743,8 | 7708,0 | 0% | 1001 |

**Interpretação.** As duas calibrações concordam no essencial: 1 pod atende no máximo
~140–147 req/s, quando a CPU chega ao limite de 1 vCPU, e a latência dispara entre ~100 e
~125 req/s, com a CPU em ~60–70% do limite, antes da utilização máxima, como prevê a teoria de
filas. Perto desse joelho, pequenas variações do ambiente (nuvem compartilhada) mudam muito a
latência; por isso os 117 req/s do primeiro baseline ficaram ora dentro, ora fora do SLO.

**RPS de saturação: 100 req/s** (2ª calibração): maior degrau com p95 abaixo de 100 ms.

**SLO:** latência p95 < 200 ms e taxa de erros < 1%, avaliados em cada fase do teste.

**Carga dos cenários** (`RPS=100`): baixa 30 req/s, média 70 req/s, alta 130 req/s (acima do
joelho e perto do máximo de 1 pod), volta 30 req/s.

## cpu-bound

_A preencher pela Rayanne: CAL_MAX usado, tabela da calibração, RPS de saturação e SLO._

## io-bound

_A preencher pela Márcia: CAL_MAX usado, tabela da calibração, RPS de saturação e SLO._
