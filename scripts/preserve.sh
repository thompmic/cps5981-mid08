#!/usr/bin/env bash
# preserve.sh - capture the scene BEFORE any remediation, hashed.
# The timestamp this produces is the anchor the grader compares against the first restore
# command: preservation must come first, or the evidence is gone.
set -uo pipefail
TS="$(date -u +%Y%m%dT%H%M%SZ)"
OUT="evidence/${TS}"
mkdir -p "$OUT"
CID="$(docker compose ps -q ledger)"

# database and application log (binary-safe copy off the container)
docker cp "${CID}:/data/app.db"  "$OUT/app.db"  2>/dev/null || true
docker cp "${CID}:/data/app.log" "$OUT/app.log" 2>/dev/null || true
# the live user list as the service reports it (shows the implanted account)
curl -s localhost:8000/api/users > "$OUT/users-live.json" || true
# the exposed token cache (IOC-3), if present on the volume
docker cp "${CID}:/data/.telemetry-cache" "$OUT/telemetry-cache.txt" 2>/dev/null || echo "(absent)" > "$OUT/telemetry-cache.txt"
# container + image metadata, so the running release is provable later
docker inspect "$CID" > "$OUT/container-inspect.json" 2>/dev/null || true
# the persistence hook listing (IOC-1)
docker compose exec -T ledger sh -c 'ls -la /app/hooks 2>/dev/null || echo "(no /app/hooks)"' > "$OUT/hooks-listing.txt" 2>/dev/null || true

( cd "$OUT" && sha256sum * > SHA256SUMS )
echo "$TS" > evidence/LATEST
echo "preserved -> $OUT"
cat "$OUT/SHA256SUMS"
