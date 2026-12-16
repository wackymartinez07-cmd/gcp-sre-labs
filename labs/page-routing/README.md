# Deliver one page, even when Pub/Sub delivers twice

[Google Cloud labs](../../README.md) · [Portfolio](https://github.com/wackymartinez07-cmd/cloud-sre-index) · `gcp-02`

A checkout outage, a capacity review and an unclassified event land on one topic. The audit trail needs all three. The on-call route needs only the outage. What happens when the outage message comes back before the first delivery is acknowledged?

![The audit route records all three events. The pager recognizes a redelivery and accepts a separate recovery page.](architecture/run.png)

## Run it

[Set up the two checkouts](../../README.md#run-locally), then run these commands from `cloud-sre-index`:

```sh
./lab prepare gcp-02
./lab demo gcp-02
./lab verify gcp-02
```

Look for two different outcomes: the repeat adds no new page, but a new recovery message still gets through. An empty pager alone could mean the subscription is broken.

## Separate routing from deduplication

The audit subscription has no severity filter. The paging subscription requires `attributes.severity = "page"`. A ticket and a message without that attribute must appear only in the audit stream.

The consumer records the page, sets the acknowledgement deadline to zero and receives it again. It compares the message ID and contents, suppresses the duplicate and acknowledges the delivery. A recovery tag exercises both routes. Verification publishes a separate page and reads both subscriptions.

[Input](fixtures/messages.json) · [Drill](src/drill.py) · [OpenTofu](infra/main.tf) · [Verification](tests/test_drill.py)

## What this tests locally

This uses [Floci Pub/Sub](https://github.com/floci-io/floci-gcp/blob/0.14.0/docs/services/pubsub.md) over loopback. No one receives a notification. The drill forces redelivery instead of waiting for a timeout, so it cannot establish real delivery latency or ordering.

<details>
<summary>Local architecture and diagram files</summary>

![An unfiltered audit subscription and a filtered pager receive different subsets of one topic.](architecture/local.svg)

[Diagram source](architecture/local.architecture.json) · [Interactive HTML](architecture/local.html) (open the downloaded file in a browser)

</details>

[Next: recover reads after disabling an old key](../key-rotation/README.md)
