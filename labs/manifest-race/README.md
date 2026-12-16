# Two writers, one release manifest

[Google Cloud labs](../../README.md) · [Portfolio](https://github.com/wackymartinez07-cmd/cloud-sre-index) · `gcp-01`

Both `alpha` and `beta` want to publish revision 2 under the same object name. Each writer believes it is first. If the later write silently replaces the earlier one, what evidence would the losing publisher have?

![One create succeeds, the competing create fails and a stale retry gets HTTP 412 without changing the replacement.](architecture/run.png)

## Run it

[Set up the two checkouts](../../README.md#run-locally), then run these commands from `cloud-sre-index`:

```sh
./lab prepare gcp-01
./lab demo gcp-01
./lab verify gcp-01
```

Expect one successful create and one **HTTP 412**. Either writer may win. The important result is that the winning bytes survive until a writer explicitly replaces that generation.

## Find the winner in storage

Both requests use `ifGenerationMatch=0`. Read the stored object and its generation to find out which request won. Submission order cannot tell you.

The next write publishes `reconciled` revision 3 using the observed generation. The stale writer tries again with the old generation. A second 412 is useful only if the final read still returns the new bytes, so verification checks both the contents and the metadata.

[Input](fixtures/manifests.json) · [Drill](src/drill.py) · [OpenTofu](infra/main.tf) · [Verification](tests/test_drill.py)

## What this tests locally

The [Floci Cloud Storage emulator](https://github.com/floci-io/floci-gcp/blob/0.14.0/docs/services/gcs.md) handles concurrent HTTP requests in a private pod. The test covers conditional writes, not cross-region replication or production latency. The application removes its objects before OpenTofu deletes the bucket.

<details>
<summary>Local architecture and diagram files</summary>

![Two writers race to create one manifest. A generation check protects the subsequent replacement.](architecture/local.svg)

[Diagram source](architecture/local.architecture.json) · [Interactive HTML](architecture/local.html) (open the downloaded file in a browser)

</details>

[Next: page once despite message redelivery](../page-routing/README.md)
