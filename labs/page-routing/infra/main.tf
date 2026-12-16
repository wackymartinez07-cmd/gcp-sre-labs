resource "google_pubsub_topic" "lab" {
  name = "${local.name}-topic"
}

resource "google_pubsub_subscription" "audit" {
  name  = "${local.name}-audit"
  topic = google_pubsub_topic.lab.id
}

resource "google_pubsub_subscription" "pager" {
  name   = "${local.name}-pager"
  topic  = google_pubsub_topic.lab.id
  filter = "attributes.severity = \"page\""
}

output "topic" {
  value = google_pubsub_topic.lab.id
}

output "audit" {
  value = google_pubsub_subscription.audit.id
}

output "pager" {
  value = google_pubsub_subscription.pager.id
}
