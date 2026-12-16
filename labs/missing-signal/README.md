# An empty error chart is not a zero

[Google Cloud labs](../../README.md) · [Portfolio](https://github.com/wackymartinez07-cmd/cloud-sre-index) · `gcp-04`

A request appears in Logging. The error chart has no points. Is the application healthy, or did Monitoring stop receiving data? Reading the logs and the metric together gives you a way to tell what the chart actually measured.

![INFO produces no error point. ERROR and CRITICAL contribute two, an empty interval stays NO_DATA, and a later error brings the sum to three.](architecture/run.png)

## Run it

[Set up the two checkouts](../../README.md#run-locally), then run these commands from `cloud-sre-index`:

```sh
./lab prepare gcp-04
./lab demo gcp-04
./lab verify gcp-04
```

Follow the sum from **2** to **3**. The empty historical interval between the two queries must return `NO_DATA`, never a numeric zero.

## Prove the signal can move

OpenTofu creates a log-based metric for `resource.type="global" AND severity>=ERROR`. The drill first writes an INFO entry and reads it back. A working log path can still produce no error points.

Next it sends INFO, ERROR and CRITICAL in one batch. Only two entries qualify. After checking an empty interval, it sends one more ERROR and polls the time series for the new total. Verification reads the stored entries and sums the points independently.

[Input](fixtures/entries.json) · [Drill](src/drill.py) · [OpenTofu](infra/main.tf) · [Verification](tests/test_drill.py)

## What this tests locally

The local [Logging](https://github.com/floci-io/floci-gcp/blob/0.14.0/docs/services/logging.md#log-based-metrics) and [Monitoring](https://github.com/floci-io/floci-gcp/blob/0.14.0/docs/services/cloud-monitoring.md) services emit points on arrival. This does not measure managed flush delays. The application deletes the log; metric descriptors and points can remain until the pod stops.

<details>
<summary>Local architecture and diagram files</summary>

![The reader compares a filtered log metric with the source entries and preserves gaps.](architecture/local.svg)

[Diagram source](architecture/local.architecture.json) · [Interactive HTML](architecture/local.html) (open the downloaded file in a browser)

</details>

[Next: repair an alert policy with no enabled route](../broken-pager/README.md)
