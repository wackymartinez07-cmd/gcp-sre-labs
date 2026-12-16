# An enabled alert can still have nowhere to go

[Google Cloud labs](../../README.md) · [Portfolio](https://github.com/wackymartinez07-cmd/cloud-sre-index) · `gcp-05`

The alert policy is enabled, and its notification channel is still listed. Someone disables the channel without changing the policy. Would a check of the policy alone notice?

![Monitoring rejects deletion of a referenced channel. A separate disable breaks the route, and OpenTofu restores it without replacing the policy.](architecture/run.png)

## Run it

[Set up the two checkouts](../../README.md#run-locally), then run these commands from `cloud-sre-index`:

```sh
./lab prepare gcp-05
./lab demo gcp-05
./lab verify gcp-05
```

Watch the saved repair plan. It should update the notification channel in place and leave the policy alone. The next plan should report no changes.

## Follow the reference to the channel

Deleting a referenced channel without force returns `FAILED_PRECONDITION`. Disabling it is different: the policy keeps the same reference, but the audit reads both resources and reports `UNROUTABLE`.

The runner reviews the drift, applies the saved correction and reads the policy and channel again. Verification checks the threshold, recipient, link and enabled state. An interrupted disable is reversed before teardown.

[Input](fixtures/channel.json) · [Drill](src/drill.py) · [OpenTofu](infra/main.tf) · [Verification](tests/test_drill.py)

## What this tests locally

The [Monitoring emulator](https://github.com/floci-io/floci-gcp/blob/0.14.0/docs/services/cloud-monitoring.md) stores a synthetic email channel at `sre@example.invalid`. The exercise proves that the configuration is routable. No email leaves the pod, and a correct link cannot prove that an on-call engineer received a page.

<details>
<summary>Local architecture and diagram files</summary>

![The audit follows the alert policy to a disabled channel and checks the repaired link.](architecture/local.svg)

[Diagram source](architecture/local.architecture.json) · [Interactive HTML](architecture/local.html) (open the downloaded file in a browser)

</details>

[Continue with gcp-burn-rate](https://github.com/wackymartinez07-cmd/gcp-burn-rate)
