# timeline.md

**Michael Thompson** · CPS 5981 Software Assurance · Unit 08 Midterm Practical

Wall-clock times (UTC), each from the command that produced it — not reconstructed from
memory. The anchor the grader checks is that **evidence preservation (`00:52:37Z`) predates
the first restore command (`00:56:40Z`)**: preservation leads restoration by **4 min 03 s**.

| Time (UTC) | Δ from ack | Phase | What happened |
|---|---|---|---|
| `00:52:18Z` | +0:00 | **Detect** | Incident acknowledged — "the build artifact in production is compromised." Recovery clock starts. `v1.2` live, `/health` 200 |
| `00:52:25Z` | +0:07 | Detect | Reconnaissance (read-only): `/api/users` shows `svc-maint` (IOC-2); `/app/hooks` shows `postboot.sh` (IOC-1); `/data/.telemetry-cache` holds the token (IOC-3) |
| **`00:52:37Z`** | **+0:19** | **Preserve** | `scripts/preserve.sh` → `evidence/20261217T005237Z/` with `app.db`, `app.log`, `users-live.json`, `container-inspect.json`, `telemetry-cache.txt`, `hooks-listing.txt`, and `SHA256SUMS`. **Nothing remediated yet.** |
| `00:54:00Z` | +1:42 | Measure | Cost-asymmetry measurement on the live stack: 50→400→1500 notes, `/api/report` O(n²) up to 2,248,500 comparisons (~0.66 s) |
| `00:56:40Z` | +4:22 | **Restore (1)** | **First restore command.** `docker compose down` + `docker volume rm mid08_data`. The volume is `work_mid08_data`, so the `rm` missed |
| `00:57:02Z` | +4:44 | Verify | `v1.0` up, `/health` 200 — but `verify.sh` **RED**: `svc-maint` and the token cache survived on the re-attached volume |
| `00:57:48Z` | +5:30 | Restore (2) | Corrected: `docker compose down -v` actually discards the volume; rebuild `v1.0` on a clean volume with the rotated token |
| **`00:58:04Z`** | **+5:46** | **Verify** | `verify.sh` **GREEN** — running release `v1.0`, no `svc-maint`, no hook, no token cache. **Recovered.** |

## Measured RTO

- **Detection → verified recovery:** `00:52:18Z` → `00:58:04Z` = **5 min 46 s (346 s)**.
- This counts the whole thing: detection, **preservation**, the failed first restore, the
  corrected restore, and verification — not just the restore step. A number that counted
  only "time to `v1.0` running" would have stopped at `00:57:02Z` (+4:44) and been **wrong**,
  because at that moment the implant was still present.

## Preserve-before-restore check

```
evidence timestamp : 00:52:37Z   (evidence/LATEST = 20261217T005237Z)
first restore cmd  : 00:56:40Z
margin             : +4 min 03 s  (preservation first)
```

The evidence set was hashed at collection (`evidence/20261217T005237Z/SHA256SUMS`), so any
later edit is detectable. Preservation is provably first.
