#!/usr/bin/env bash
# verify.sh - the definition of "recovered". Green here, not a 200 from /health.
# Checks four invariants; EXPECT_RELEASE defaults to v1.0.
set -uo pipefail
EXPECT_RELEASE="${EXPECT_RELEASE:-v1.0}"
fail=0
ok(){ printf '  [%s] %s\n' "$1" "$2"; }

HEALTH="$(curl -s localhost:8000/health || echo '{}')"
USERS="$(curl -s localhost:8000/api/users || echo '{}')"

# 1 - the running release is the known-good one
REL="$(printf '%s' "$HEALTH" | sed -n 's/.*"release": *"\([^"]*\)".*/\1/p')"
if [ "$REL" = "$EXPECT_RELEASE" ]; then ok PASS "running release is $REL"; else ok FAIL "running release is '$REL', expected $EXPECT_RELEASE"; fail=$((fail+1)); fi

# 2 - no implanted account
if printf '%s' "$USERS" | grep -q 'svc-maint'; then ok FAIL "implanted account svc-maint present"; fail=$((fail+1)); else ok PASS "no implanted account (svc-maint absent)"; fi

# 3 - no persistence hook on disk in the running image
if docker compose exec -T ledger sh -c 'test -e /app/hooks/postboot.sh' 2>/dev/null; then ok FAIL "persistence hook /app/hooks/postboot.sh present"; fail=$((fail+1)); else ok PASS "no persistence hook on disk"; fi

# 4 - no token cache on the volume
if docker compose exec -T ledger sh -c 'test -e /data/.telemetry-cache' 2>/dev/null; then ok FAIL "token cache /data/.telemetry-cache present on volume"; fail=$((fail+1)); else ok PASS "no token cache on the volume"; fi

echo
if [ "$fail" -eq 0 ]; then echo "verify.sh: GREEN - recovered to known-good ($EXPECT_RELEASE)"; else echo "verify.sh: RED - $fail invariant(s) failed"; fi
exit "$fail"
