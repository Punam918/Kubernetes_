#!/usr/bin/env bash
# deploy.sh — Deploy todo-api to Kubernetes via Helm
set -euo pipefail

# ── Config ────────────────────────────────────────────────────────────────────
RELEASE="todo-api"
NAMESPACE="todo-app"
CHART="./helm/todo-api"
ENV="${1:-staging}"
TAG="${2:-latest}"

# ── Helpers ───────────────────────────────────────────────────────────────────
log()  { echo "[$(date '+%Y-%m-%dT%H:%M:%S')] INFO  $*"; }
warn() { echo "[$(date '+%Y-%m-%dT%H:%M:%S')] WARN  $*" >&2; }
die()  { echo "[$(date '+%Y-%m-%dT%H:%M:%S')] ERROR $*" >&2; exit 1; }

# ── Pre-flight checks ─────────────────────────────────────────────────────────
command -v helm   >/dev/null || die "helm not found"
command -v kubectl>/dev/null || die "kubectl not found"
kubectl cluster-info >/dev/null 2>&1 || die "Cannot connect to Kubernetes cluster"

log "Deploying release=$RELEASE env=$ENV tag=$TAG"

# ── Create namespace if missing ───────────────────────────────────────────────
kubectl create namespace "$NAMESPACE" --dry-run=client -o yaml | kubectl apply -f -

# ── Deploy ────────────────────────────────────────────────────────────────────
EXTRA_ARGS=""
if [[ "$ENV" == "production" ]]; then
  EXTRA_ARGS="--set replicaCount=3 --set autoscaling.minReplicas=3"
else
  EXTRA_ARGS="--set replicaCount=2 --set autoscaling.minReplicas=2 --set autoscaling.maxReplicas=5"
fi

helm upgrade --install "$RELEASE" "$CHART" \
  --namespace "$NAMESPACE" \
  --set image.tag="$TAG" \
  --set env.APP_ENV="$ENV" \
  $EXTRA_ARGS \
  --atomic \
  --timeout 10m \
  --wait \
  --history-max 10

log "Deployment complete."

# ── Verify ────────────────────────────────────────────────────────────────────
log "Verifying rollout..."
kubectl rollout status deployment/"$RELEASE" -n "$NAMESPACE" --timeout=5m

READY=$(kubectl get deployment "$RELEASE" -n "$NAMESPACE" \
  -o jsonpath='{.status.readyReplicas}')
DESIRED=$(kubectl get deployment "$RELEASE" -n "$NAMESPACE" \
  -o jsonpath='{.spec.replicas}')

if [[ "$READY" -ne "$DESIRED" ]]; then
  die "Only $READY/$DESIRED replicas ready after deploy"
fi

log "All $READY replicas ready. Deploy succeeded!"
