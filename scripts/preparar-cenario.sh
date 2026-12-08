#!/bin/bash
# Deixa uma aplicação no estado inicial e aplica a política do cenário.
# Remove HPA/VPA anteriores DESTA aplicação, reaplica o Deployment dela do
# apps.yaml, volta para 1 réplica, recria o pod (para desfazer mudanças de
# recursos feitas pelo VPA) e aplica o cenário.
#
# Uso: ./scripts/preparar-cenario.sh <app> <baseline|hpa-a|hpa-b|vpa-a|vpa-b>
set -e

APP=${1:?informe a aplicação}
CENARIO=${2:?informe o cenário}
DIR=$(cd "$(dirname "$0")/../k8s" && pwd)
K=${KUBECTL:-"minikube kubectl --"}

$K delete hpa "$APP-hpa" --ignore-not-found
$K delete vpa "$APP-vpa" --ignore-not-found
# Só o Deployment desta aplicação (o filtro -l não toca nas outras)
$K apply -f "$DIR/apps.yaml" -l app="$APP"
$K scale deploy/"$APP" --replicas=1
$K rollout restart deploy/"$APP"
$K rollout status deploy/"$APP" --timeout=300s

if [ "$CENARIO" != baseline ]; then
  $K apply -f "$DIR/autoscaling/$APP/$CENARIO.yaml"
fi
echo "Aguardando 60 s para o Metrics Server/VPA coletarem as primeiras amostras..."
sleep 60
$K get deploy,pods -l app="$APP"
$K get hpa "$APP-hpa" 2>/dev/null || true
$K get vpa "$APP-vpa" 2>/dev/null || true
echo "Pronto: inicie o coletor e depois o k6."
