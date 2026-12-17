# recovery-transcript.md

**Michael Thompson** · CPS 5981 Software Assurance · Unit 08 Midterm Practical
**Date:** 2026-12-17 (UTC)

## Summary

The compromised release `v1.2` was live in production, answering `200` from `/health` —
which is exactly the problem, because a healthy response says nothing about whether the
adversary is gone. I acknowledged the incident at `00:52:18Z`, **preserved the scene
before touching anything** (`00:52:37Z`, 19 s later), identified three indicators of
compromise, and recovered by the reference path: **rebuild from the known-good `v1.0` on a
clean volume and rotate the exposed token** — not a rollback to `v1.1`, which shares the
implant. My first restore attempt left the implant in place and `verify.sh` caught it; the
corrected restore reached green. Measured RTO to a *verified* recovery was **5.8 minutes**.

## The known-good state, named explicitly

**`v1.0` — predates the compromise.** `v1.1` introduced the implant and `v1.2` inherited
it, so rolling `v1.2` back to `v1.1` keeps the adversary. Only `v1.0` is a real recovery
point, and because the implant also lives on the data volume (IOC-3), recovery is a
rebuild from `v1.0` source **on a clean volume**, not a redeploy of any stored artifact.

## The three indicators of compromise (all removed by the recovery)

| IoC | Type | What I found | Removed by |
|---|---|---|---|
| IOC-1 | persistence | `/app/hooks/postboot.sh` present in the running image | rebuilding from `v1.0` (its image never shipped the hook) |
| IOC-2 | persistence | `svc-maint` admin account in `/api/users`, re-armed on every boot by the hook | clean volume + no hook to reseed it |
| IOC-3 | exposure | the API token written to `/data/.telemetry-cache` on the volume | discarding the volume (`docker compose down -v`) |

A recovery that undid only one or two of these would leave the adversary a way back. The
hook (IOC-1) re-creates the account (IOC-2), and the token (IOC-3) survives an image
rebuild because it is on the volume — so all three had to go, which is why "restart" and
"roll back one release" both fail.

## The commands I ran, in order

```bash
# --- stand up what is "in production" (the compromised release) ---
export API_TOKEN=s3cr3t-rotate-me
RELEASE=v1.2 docker compose up -d --build
curl -s localhost:8000/health            # {"status":"ok","release":"v1.2"} - healthy, and compromised

# --- INCIDENT ACKNOWLEDGED 00:52:18Z - recovery clock starts ---

# --- reconnaissance: what did the adversary leave? (read-only, before any change) ---
curl -s localhost:8000/api/users                                   # IOC-2: svc-maint admin
docker compose exec ledger ls -la /app/hooks                       # IOC-1: postboot.sh
docker compose exec ledger cat /data/.telemetry-cache              # IOC-3: exposed token

# --- PRESERVE FIRST 00:52:37Z (before any restore) ---
bash scripts/preserve.sh                 # evidence/20261217T005237Z/ + SHA256SUMS + LATEST

# --- recover: wipe the volume, rotate the token, rebuild from v1.0 ---
docker compose down -v                   # -v discards the tainted volume (see finding below)
export API_TOKEN="rotated-1797469006"    # rotate the exposed secret
RELEASE=v1.0 docker compose up -d --build

# --- verify: this is the definition of "recovered", not a 200 from /health ---
EXPECT_RELEASE=v1.0 bash scripts/verify.sh    # GREEN - four invariants pass
```

## Why this path, and why not the other two

- **Roll back to `v1.1`** — fastest, and wrong. `v1.1` is where the implant entered;
  `v1.2` merely added to it. A rollback restores a release that contains the adversary and
  produces a green deployment that feels like recovery. The lecture's 11-minute case did
  this; it optimised for restoration, not for safety.
- **Restore the data volume from a backup** — looks safe, isn't. The token cache (IOC-3)
  and the implanted account (IOC-2) live *on the volume*. Restoring the volume as it was
  "just before the incident" restores the compromise with it.
- **Rebuild from `v1.0` on a clean volume + rotate the token** — slower, correct. It starts
  from a state that predates the compromise, removes the on-volume persistence, and burns
  the exposed credential. It is the only path where `verify.sh` goes green.

## The finding that `verify.sh` caught (kept in deliberately)

My first restore ran `docker compose down` (no `-v`) and then `docker volume rm mid08_data`
— but Compose had named the volume **`work_mid08_data`** (project-dir prefix), so the `rm`
missed, the old tainted volume was re-attached to the new `v1.0` container, and the
recovery *looked* done: `v1.0` running, `/health` 200. `verify.sh` was **RED** —
`svc-maint present`, `token cache present` — because the volume carried IOC-2 and IOC-3
forward. The corrected restore used `docker compose down -v`, which actually discarded the
volume, and `verify.sh` went green.

This is the whole lesson of the practical in one mistake: **a 200 from `/health` is not
recovery; green on `verify.sh` is.** The full before/after is in `timeline.md`, and the two
`verify.sh` runs (RED then GREEN) are the proof.

## Cost-asymmetry fix (Concept 3)

`/api/report` compared every note against every other note on every request — O(n²), **2,248,500**
comparisons at 1,500 notes, ~0.66 s for one cheap GET. I capped the input (reject `q` shorter
than 3 characters), bounded the scan (5,000 rows), and replaced the nested loop with a
single O(n) pass plus a closed-form `m·(m−1)` pair count. Same answer (2,248,500), ~0.084 s
— and flat as `n` grows. Measurements in `report-measurement.txt`.
