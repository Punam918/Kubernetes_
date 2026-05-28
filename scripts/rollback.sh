#!/usr/bin/env bash
# rollback.sh — Roll back todo-api to a previous Helm revision
set -euo pipefail

RELEASE="todo-api"
NAMESPACE="todo-app"
REVISION="${1:-0}"   # 0 = previous release

log()  { echo "[$(date '+%Y-%m-%dT%H:%M:%S')] INFO  $*"; }
die()  { echo "[$(date '+%Y-%m-%dT%H:%M:%S')] ERROR $*" >&2; exit 1; }

command -v helm    >/dev/null || die "helm not found"
command -v kubectl >/dev/null || die "kubectl not found"

log "Current Helm history for $RELEASE:"
helm history "$RELEASE" -n "$NAMESPACE" --max 5

if [[ "$REVISION" -eq 0 ]]; then
  log "Rolling back to previous revision..."
else
  log "Rolling back to revision $REVISION..."
fi

helm rollback "$RELEASE" "$REVISION" \
  --namespace "$NAMESPACE" \
  --wait \
  --timeout 5m

log "Verifying rollback..."
kubectl rollout status deployment/"$RELEASE" -n "$NAMESPACE" --timeout=5m

CURRENT_REV=$(helm history "$RELEASE" -n "$NAMESPACE" --max 1 \
  | tail -1 | awk '{print $1}')
log "Now running Helm revision $CURRENT_REV. Rollback complete."
