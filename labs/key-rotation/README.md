# Which ciphertext breaks when you disable the old key?

[Google Cloud labs](../../README.md) · [Portfolio](https://github.com/wackymartinez07-cmd/cloud-sre-index) · `gcp-03`

After rotation, new writes use v2. Older configuration still depends on v1. A smoke test that encrypts and decrypts only new data will pass even if the service can no longer read the previous release.

![The local emulator rejects old ciphertext while v1 is disabled. Version 2 works throughout, and both reads succeed after v1 is enabled again.](architecture/run.png)

## Run it

[Set up the two checkouts](../../README.md#run-locally), then run these commands from `cloud-sre-index`:

```sh
./lab prepare gcp-03
./lab demo gcp-03
./lab verify gcp-03
```

Start with a successful read under v1. Once v2 is primary, both ciphertexts should decrypt. Watch what happens to each read when the drill disables v1 and then re-enables it.

## The check that caught an emulator bug

Promoting v2 changes the default for encryption. It does not revoke v1. After the service confirms v1 is `DISABLED`, decrypting its ciphertext must return **HTTP 400 `FAILED_PRECONDITION`**. The same key must still decrypt the v2 ciphertext.

Stock [Floci GCP 0.14.0](https://github.com/floci-io/floci-gcp/blob/0.14.0/src/main/java/io/floci/gcp/services/cloudkms/CloudKmsService.java#L515-L525) returned HTTP 200 instead. The [local build](https://github.com/wackymartinez07-cmd/cloud-sre-index/blob/main/ops/floci-gcp-kms.patch) checks the version named by the ciphertext inside the emulator. The client still sends both requests. Independent reads confirm that v2 is primary, v1 is enabled again and both plaintexts match the fixture.

[Input](fixtures/config.json) · [Drill](src/drill.py) · [OpenTofu](infra/main.tf) · [Verification](tests/test_drill.py)

## What this tests locally

The drill tests manual rotation and the [key-state rule](https://cloud.google.com/kms/docs/key-states), not [managed KMS propagation time](https://cloud.google.com/kms/docs/consistency), hardware protection or IAM. Cleanup restores v1 as primary and schedules the extra version for destruction. The remaining key identities disappear with the in-memory emulator.

<details>
<summary>Local architecture and diagram files</summary>

![The ciphertext selects the version to check. Changing the primary does not disable the old key.](architecture/local.svg)

[Diagram source](architecture/local.architecture.json) · [Interactive HTML](architecture/local.html) (open the downloaded file in a browser)

</details>

[Next: distinguish a quiet interval from missing telemetry](../missing-signal/README.md)
