# risk-register.md

**Michael Thompson** · CPS 5981 Software Assurance · Unit 08 Midterm Practical

Entries changed by what *this* exercise revealed — not generic. Heaviest-weighted
artifact, because reassessing mission risk is the point. "Before" is the assumption I held
walking in; "After" is what the practical demonstrated.

| # | Risk | Before | After | What the exercise revealed / the change |
|---|---|---|---|---|
| RR-01 | **Adversarial recovery — rolling back keeps the adversary** | Low: "roll back to the last good release" is the standard play | **High** | `v1.1` and `v1.2` share the implant. The fast, instinctive recovery (roll back one release) restores the compromise and looks successful. Recovery must identify the *first clean* release, not the previous one. |
| RR-02 | **Credential exposure survives an image rebuild** | Medium: rotate the token after an incident | **High** | The implant wrote the token to `/data/.telemetry-cache` **on the volume** (IOC-3), so it survived every image rebuild. Rotation is necessary but not sufficient — the exposed copy must also be destroyed, which means discarding the volume. Rotate **and** wipe. |
| RR-03 | **Post-compromise data is suspect, not precious** | Low: minimise data loss (low RPO) in recovery | **Medium** | An admin-capable implant means data written during the compromise cannot be trusted. Minimising RPO by restoring the "latest" backup maximises the chance of carrying the adversary's writes forward. The right backup is the newest one that provably predates IOC introduction. |
| RR-04 | **"Healthy" is not "recovered"** | Medium: a 200 from `/health` confirms the service is back | **High** | My first restore returned `/health` 200 with `v1.0` running and was still compromised — `svc-maint` and the token cache survived on a re-attached volume. `verify.sh` (four invariants) caught it; `/health` could not. Availability checks and integrity checks are different instruments. |
| RR-05 | **Persistence is multi-layered; partial eradication fails** | Medium: find the implant and remove it | **High** | Three IoCs reinforced each other: the hook (IOC-1) re-created the account (IOC-2) on every boot, and the token (IOC-3) survived rebuilds on the volume. Removing any one or two leaves a path back. Eradication has to be complete and verified, not incremental. |
| RR-06 | **Cost asymmetry — one cheap request, quadratic server work** | Not on the register | **Medium** | `/api/report` did O(n²) work per GET: 2,248,500 comparisons at 1,500 notes (~0.66 s), 25 M at 5,000 notes. An unauthenticated-looking read is a denial-of-service lever. Capped the input and bounded the scan; cost dropped to ~0.084 s and went flat in `n`. |
| RR-07 | **Volume-naming assumptions break eradication** | Not on the register | **Medium** | `docker volume rm mid08_data` silently missed because Compose named it `work_mid08_data`. The eradication *appeared* to run and did nothing. Destructive recovery steps must be verified by their effect (volume gone), not assumed from a clean exit code. |

## The two the rubric asks for, explicitly

- **About adversarial recovery:** RR-01 (rolling back keeps the adversary) and RR-05
  (multi-layered persistence). The core finding is that "recover" and "restore the previous
  release" are different actions, and the difference is the whole incident.
- **About credential exposure:** RR-02. The token's exposure outlived the image because it
  was on the volume; rotation closed the value, wiping the volume closed the copy, and only
  doing both reached green.

## Residual risk after this recovery

- The rotated token (`rotated-1797469006`) is a lab value; in production rotation must
  happen **at the issuer first**, and I cannot prove revocation of the old value here (it
  points at `telemetry.ledger.invalid`, which does not exist).
- `verify.sh` checks four invariants against *this* implant. A different implant with a
  fourth persistence mechanism would pass all four and still be present — the check is only
  as complete as the IoC set it encodes. Owner: Michael Thompson; review on each new IoC.
