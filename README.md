# Google Cloud incident labs

[Portfolio](https://github.com/wackymartinez07-cmd/cloud-sre-index) · [Choose a lab](#choose-a-lab) · [Run locally](#run-locally) · [Recorded checks](https://github.com/wackymartinez07-cmd/cloud-sre-index/blob/main/verification.json)

A key rotation looks healthy because new writes decrypt. Then the previous release tries to load its configuration. Start with [key rotation](labs/key-rotation/README.md) to see why a smoke test needs both old and new ciphertext.

![The local emulator rejects old ciphertext while v1 is disabled. Version 2 works throughout, and both reads succeed after v1 is enabled again.](labs/key-rotation/architecture/run.png)

## Choose a lab

| Lab | Incident | Evidence to look for |
|---|---|---|
| [`gcp-01` · Cloud Storage](labs/manifest-race/README.md) | Two publishers create the same manifest. Who won? | A stale retry gets 412 and leaves the replacement intact. |
| [`gcp-02` · Pub/Sub](labs/page-routing/README.md) | Will a redelivered outage send two pages? | The audit route records all three events; the pager skips the repeat. |
| [`gcp-03` · Cloud KMS](labs/key-rotation/README.md) | Which read fails when v1 is disabled? | Only the old ciphertext fails. Both reads work after recovery. |
| [`gcp-04` · Logging & Monitoring](labs/missing-signal/README.md) | Does a blank chart mean zero errors? | The test distinguishes an empty interval from a measured count. |
| [`gcp-05` · Cloud Monitoring](labs/broken-pager/README.md) | Can an enabled policy point to a disabled channel? | A saved plan restores the channel in place. |

## Run locally

Use an empty parent directory on Linux x86-64. You need access to both repositories, Python 3.11+, rootless Podman with user namespaces and cgroup v2, and public downloads during setup. No cloud account or cloud credentials are needed.

The first preparation requires GNU `patch`. It compiles [Floci GCP 0.14.0 with a local KMS fix](https://github.com/wackymartinez07-cmd/cloud-sre-index/blob/main/ops/floci-gcp-kms.patch) inside a container. All five labs use the same build. The [blocker report](https://github.com/wackymartinez07-cmd/cloud-sre-index/blob/main/blockers.md) compares the unexpected HTTP 200 on stock 0.14.0 with the corrected HTTP 400.

```sh
git clone https://github.com/wackymartinez07-cmd/cloud-sre-index.git
git clone https://github.com/wackymartinez07-cmd/gcp-sre-labs.git
cd cloud-sre-index
./lab prepare gcp-03
./lab demo gcp-03
./lab verify gcp-03
```

Already have both checkouts? Run only the `./lab` commands from `cloud-sre-index`. To try a different lab, use its ID in all three commands. Keep the two directories side by side.

- `prepare` downloads the pinned tools and builds the runner.
- `demo` walks through the incident in a disposable pod. The screenshot shows selected output from a local run.
- `verify` starts fresh, checks the service state independently and fails if cleanup leaves resources behind.

Read the service response for the disabled version. The old ciphertext must fail with `FAILED_PRECONDITION`; the new ciphertext must still decrypt. A pair of successful decryptions during the fault would fail the exercise.

## Take it further

[Google Cloud burn-rate alerting](https://github.com/wackymartinez07-cmd/gcp-burn-rate) combines redelivery and missing data. An interrupted controller must finish one page intent without opening a second incident.
