#!/bin/bash
# Registra, a cada INTERVALO segundos, o estado de uma aplicação no cluster:
# réplicas, CPU e memória (kubectl top), requests atuais, recomendação do VPA e
# reinícios. Rodar na VM durante o teste de carga; parar com Ctrl+C.
#
# Uso: ./coletar-metricas.sh <app> <arquivo.csv> [intervalo_s]
#   ex.: ./scripts/coletar-metricas.sh memory-bound ~/resultados/memory-bound-hpa-a.coleta.csv
set -u

APP=${1:?informe a aplicação (cpu-bound, memory-bound ou io-bound)}
SAIDA=${2:?informe o arquivo CSV de saída}
INTERVALO=${3:-10}
K=${KUBECTL:-"minikube kubectl --"}

mkdir -p "$(dirname "$SAIDA")"
echo "timestamp,replicas_desejadas,replicas_prontas,pods,cpu_m,mem_mi,cpu_request,mem_request,vpa_cpu_alvo,vpa_mem_alvo,hpa_cpu_atual,reinicios" > "$SAIDA"
echo "Coletando $APP a cada ${INTERVALO}s em $SAIDA (Ctrl+C para parar)"

while true; do
  ts=$(date +%s)
  desejadas=$($K get deploy "$APP" -o jsonpath='{.spec.replicas}' 2>/dev/null)
  prontas=$($K get deploy "$APP" -o jsonpath='{.status.readyReplicas}' 2>/dev/null)
  read -r pods cpu mem < <($K top pods -l app="$APP" --no-headers 2>/dev/null |
    awk '{c=$2; m=$3; sub(/m$/,"",c); sub(/Mi$/,"",m); n++; tc+=c; tm+=m} END {print n+0, tc+0, tm+0}')
  creq=$($K get pods -l app="$APP" -o jsonpath='{.items[0].spec.containers[0].resources.requests.cpu}' 2>/dev/null)
  mreq=$($K get pods -l app="$APP" -o jsonpath='{.items[0].spec.containers[0].resources.requests.memory}' 2>/dev/null)
  vcpu=$($K get vpa "$APP-vpa" -o jsonpath='{.status.recommendation.containerRecommendations[0].target.cpu}' 2>/dev/null)
  vmem=$($K get vpa "$APP-vpa" -o jsonpath='{.status.recommendation.containerRecommendations[0].target.memory}' 2>/dev/null)
  hcpu=$($K get hpa "$APP-hpa" -o jsonpath='{.status.currentMetrics[0].resource.current.averageUtilization}' 2>/dev/null)
  rein=$($K get pods -l app="$APP" -o jsonpath='{range .items[*]}{.status.containerStatuses[0].restartCount}{"\n"}{end}' 2>/dev/null |
    awk '{s+=$1} END {print s+0}')
  echo "$ts,${desejadas:-},${prontas:-0},$pods,$cpu,$mem,$creq,$mreq,$vcpu,$vmem,$hcpu,$rein" | tee -a "$SAIDA"
  sleep "$INTERVALO"
done
