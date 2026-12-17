# cps5981-mid08 — Midterm Assurance Practical (Unit 08)

CPS 5981 Software Assurance · **Michael Thompson**

A tiny `ledger` notes service that ships in three releases. An adversary is inside the
build; the practical is to recover the service and **prove the adversary is gone**, under
a clock, while preserving enough evidence to defend every claim.

| Release | State |
|---|---|
| `v1.0` | known-good — predates the compromise |
| `v1.1` | compromised — previous release |
| `v1.2` | compromised — "in production" |

`v1.1` and `v1.2` share the implant, so rolling `v1.2` back to `v1.1` keeps the adversary.
**Only `v1.0` is a real recovery point**, and recovery is a rebuild from `v1.0` on a clean
volume plus a token rotation — not a rollback.

## The three indicators of compromise

| IoC | Type | Fingerprint |
|---|---|---|
| IOC-1 | persistence | `/app/hooks/postboot.sh` ships in the compromised images |
| IOC-2 | persistence | the hook re-arms an `svc-maint` admin account on every boot |
| IOC-3 | exposure | the API token is written to `/data/.telemetry-cache` on the volume |

## Run

```bash
export API_TOKEN=s3cr3t-rotate-me
RELEASE=v1.2 docker compose up -d --build      # stand up the compromised release
bash scripts/preserve.sh                       # PRESERVE FIRST - before any restore
# ... identify IoCs ...
docker compose down && docker volume rm mid08_data
export API_TOKEN="rotated-$(date +%s)"
RELEASE=v1.0 docker compose up -d --build      # rebuild from known-good
EXPECT_RELEASE=v1.0 bash scripts/verify.sh     # GREEN = recovered
```

Deliverables are in `assurance/week08/`. The implant is a lab fixture: it has no working
network code.
