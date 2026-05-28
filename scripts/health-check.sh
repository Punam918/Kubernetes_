#!/usr/bin/env bash
# health-check.sh — Verify all components of the todo-app stack
set -euo pipefail

BASE_URL="${1:-http://localhost:5000}"
PASS=0; FAIL=0

check() {
  local name="$1"; local cmd="$2"
  if eval "$cmd" >/dev/null 2>&1; then
    echo "  [PASS] $name"
    ((PASS++))
  else
    echo "  [FAIL] $name"
    ((FAIL++))
  fi
}

echo "=== Todo API Health Check ==="
echo "Target: $BASE_URL"
echo ""

echo "--- HTTP Endpoints ---"
check "GET /healthz returns 200"  "curl -sf $BASE_URL/healthz"
check "GET /readyz returns 200"   "curl -sf $BASE_URL/readyz"
check "GET /metrics returns 200"  "curl -sf $BASE_URL/metrics"

echo ""
echo "--- API Endpoints ---"
check "GET /api/v1/todos returns 200" \
  "curl -sf $BASE_URL/api/v1/todos"
check "POST /api/v1/todos creates todo" \
  "curl -sf -X POST $BASE_URL/api/v1/todos \
     -H 'Content-Type: application/json' \
     -d '{\"title\": \"health-check-test\"}'"
check "GET /api/v1/todos/9999 returns 404" \
  "curl -sf -o /dev/null -w '%{http_code}' $BASE_URL/api/v1/todos/9999 | grep -q 404"

echo ""
echo "--- Kubernetes (if configured) ---"
if command -v kubectl >/dev/null 2>&1; then
  check "Pods running in todo-app namespace" \
    "kubectl get pods -n todo-app --field-selector=status.phase=Running | grep -q todo-api"
  check "HPA exists" \
    "kubectl get hpa todo-api -n todo-app"
  check "PDB exists" \
    "kubectl get pdb todo-api -n todo-app"
else
  echo "  [SKIP] kubectl not available"
fi

echo ""
echo "=== Results: $PASS passed, $FAIL failed ==="
[[ $FAIL -eq 0 ]] || exit 1
