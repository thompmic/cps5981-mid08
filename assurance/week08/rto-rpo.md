# rto-rpo.md

**Michael Thompson** · CPS 5981 Software Assurance · Unit 08 Midterm Practical

## Targets vs achieved

| Metric | Stated (policy) | Achieved (measured) | Gap |
|---|---|---|---|
| **RTO** | 15 min to a **verified** known-good state | **5 min 46 s** (346 s) | Met — with 9 min to spare |
| **RPO** | ≤ 5 min of data loss acceptable | **All post-compromise data discarded by design** | See below |
| Measured RPO (data actually lost) | — | The notes written after the compromise, intentionally not retained | — |
| Who declared it over | — | Michael Thompson, on `verify.sh` GREEN at `00:58:04Z` — not on `/health` 200 | — |

## The RTO gap, explained

The stated RTO is 15 minutes; I met it in 5:46. But the number that matters is **what the
clock was measuring.** My measured RTO counts detection, preservation, a *failed* first
restore, the corrected restore, and verification. Had I defined RTO as "time to the service
answering `200`", I would have recorded **4:44** (at `00:57:02Z`) and declared victory while
`svc-maint` and the exposed token were still present on the volume. The extra 1 min 02 s
between that false finish and the real one is the cost of insisting on `verify.sh` green,
and it is the most important 62 seconds in the exercise.

So the gap is not between 15 min and 5:46. The gap worth naming is between **"restored"
(4:44, wrong)** and **"verified recovered" (5:46, right)** — a 22 % longer RTO that buys the
only thing recovery is for: evidence the adversary is gone.

## RPO, and why "data loss" is the wrong frame here

Conventional RPO asks how much data you can afford to lose. This incident inverts it:
the data written while the system was compromised is **suspect**, not precious. The implant
had an admin account (`svc-maint`) and could have written or altered notes. Restoring that
data to minimise RPO would have minimised data loss and *maximised* the chance of carrying
the adversary's writes forward.

- **Measured RPO (clean data lost):** the three seed users (`alice`, `bob`, `carol`) are
  reconstructed on boot from known-good `v1.0`, so no *trusted* data was lost.
- **Deliberately discarded:** every note written after the compromise, because its
  integrity cannot be established. That is a *choice*, recorded in `risk-register.md`
  (RR-03), not a failure to meet RPO.

In a real system the resolution is an **immutable, pre-compromise backup** restored to a
point the evidence (preservation set, timeline) shows predates IOC introduction — never the
"latest" backup, which is the one most likely to contain the implant.

## What "declared over" rests on

I declared the incident over on four verified invariants, not on availability:

```
[PASS] running release is v1.0
[PASS] no implanted account (svc-maint absent)
[PASS] no persistence hook on disk
[PASS] no token cache on the volume
verify.sh: GREEN
```

Plus a rotated credential (`rotated-1797469006`, replacing the `s3cr3t-rotate-me` value the
implant had exposed on the volume) and a hashed evidence set that predates the first restore.
Availability was regained at 4:44; **recovery** was declared at 5:46.
