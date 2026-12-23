#!/usr/bin/env bash
# Starts a local three-node Paladin 1.0.0 network in Docker with kind. Needs Docker, kubectl, curl. Nothing outside the work folder is changed.
# Usage: setup.sh WORK_FOLDER
set -euo pipefail
W=$1; mkdir -p "$W/bin"; cd "$W"; export PATH=$W/bin:$PATH KUBECONFIG=$W/kubeconfig HELM_CACHE_HOME=$W/helm/cache HELM_CONFIG_HOME=$W/helm/config HELM_DATA_HOME=$W/helm/data
t() { date -u +%H:%M:%S; }
[ -x bin/kind ] || { curl -sSLo bin/kind https://github.com/kubernetes-sigs/kind/releases/download/v0.33.0/kind-linux-amd64; chmod +x bin/kind; }
[ -x bin/helm ] || { curl -sSL https://get.helm.sh/helm-v3.16.4-linux-amd64.tar.gz | tar xz; mv linux-amd64/helm bin/; }
[ -f paladin-kind.yaml ] || curl -sSLO https://raw.githubusercontent.com/LFDT-Paladin/paladin/v1.0.0/operator/paladin-kind.yaml
[ -f devnet.yaml ] || curl -sSLO https://github.com/LFDT-Paladin/paladin/releases/download/v1.0.0/devnet.yaml
echo "$(t) tools: $(kind version) helm $(helm version --short)"; cat paladin-kind.yaml | head -60; grep -E "^kind:" devnet.yaml | sort | uniq -c
kind get clusters | grep -qx glimor-paladin || kind create cluster --name glimor-paladin --config paladin-kind.yaml --kubeconfig "$KUBECONFIG" --wait 180s
echo "$(t) cluster ready"
helm repo add paladin https://LFDT-Paladin.github.io/paladin --force-update; helm repo add jetstack https://charts.jetstack.io --force-update; helm search repo paladin
helm upgrade --install paladin-crds paladin/paladin-operator-crd --version 1.0.0
helm upgrade --install cert-manager --namespace cert-manager --version v1.16.1 jetstack/cert-manager --create-namespace --set crds.enabled=true --wait --timeout 10m
echo "$(t) cert-manager ready"
helm upgrade --install paladin paladin/paladin-operator --version 1.0.0 -n paladin --create-namespace --wait --timeout 15m
echo "$(t) operator ready"
for i in $(seq 1 90); do kubectl -n paladin get pods --no-headers; n=$(kubectl -n paladin get pods --no-headers | grep -cE "^paladin-node.* 2/2 +Running" || true); echo "$(t) nodes ready: $n"; [ "$n" = 3 ] && break; sleep 10; done
kubectl -n paladin get paladindomains,paladinregistries,smartcontractdeployments 2>/dev/null || true
echo "$(t) done"
