#!/bin/bash
# Instala o Metrics Server (addon do Minikube) e o Vertical Pod Autoscaler (VPA).
# Rodar na VM, uma unica vez, com o Minikube ativo:
#   ./scripts/install-autoscalers.sh
set -e

VPA_TAG=vertical-pod-autoscaler-1.8.1

echo "== Metrics Server"
minikube addons enable metrics-server

echo "== Dependências do script do VPA (git e openssl)"
command -v git >/dev/null && command -v openssl >/dev/null || sudo apt-get install -y git openssl

minikube kubectl -- version --client >/dev/null
KBIN=$(ls -d "$HOME"/.minikube/cache/linux/amd64/v*/kubectl | sort -V | tail -1)
TMPBIN=$(mktemp -d)
ln -s "$KBIN" "$TMPBIN/kubectl"
export PATH="$TMPBIN:$PATH"

echo "== VPA ($VPA_TAG)"
if [ ! -d "$HOME/autoscaler" ]; then
  git clone --depth 1 --filter=blob:none --sparse --branch "$VPA_TAG" \
    https://github.com/kubernetes/autoscaler.git "$HOME/autoscaler"
  git -C "$HOME/autoscaler" sparse-checkout set vertical-pod-autoscaler
fi
cd "$HOME/autoscaler/vertical-pod-autoscaler"
./hack/vpa-up.sh

echo "== Aguardando os componentes"
kubectl -n kube-system rollout status deploy/metrics-server --timeout=180s
for c in vpa-recommender vpa-updater vpa-admission-controller; do
  kubectl -n kube-system rollout status deploy/$c --timeout=180s
done
kubectl get crd verticalpodautoscalers.autoscaling.k8s.io
rm -rf "$TMPBIN"
echo "Instalação concluída."
