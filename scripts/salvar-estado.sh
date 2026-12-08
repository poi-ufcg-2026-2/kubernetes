#!/bin/bash
# Salva, ao fim de um cenário, a descrição do HPA/VPA, os pods e os eventos
# Uso: ./salvar-estado.sh <app> <cenario> <pasta>
set -u
APP=${1:?}; CENARIO=${2:?}; PASTA=${3:?}
K=${KUBECTL:-"minikube kubectl --"}
mkdir -p "$PASTA"
ARQ="$PASTA/$APP-$CENARIO.estado.txt"
{
  echo "### $(date -Is)"
  echo "### pods";     $K get pods -l app="$APP" -o wide
  echo "### recursos"; $K get pods -l app="$APP" -o jsonpath='{range .items[*]}{.metadata.name}{"  "}{.spec.containers[0].resources}{"\n"}{end}'
  echo "### hpa";      $K describe hpa "$APP-hpa" 2>&1
  echo "### vpa";      $K describe vpa "$APP-vpa" 2>&1
  echo "### eventos";  $K get events --sort-by=.lastTimestamp 2>&1 | grep -E "$APP|NAME" | tail -60
} > "$ARQ"
echo "Salvo em $ARQ"
