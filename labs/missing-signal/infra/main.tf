resource "google_logging_metric" "lab" {
  name   = local.name
  filter = "resource.type=\"global\" AND severity>=ERROR"

  metric_descriptor {
    metric_kind = "DELTA"
    value_type  = "INT64"
  }
}

output "metric" {
  value = google_logging_metric.lab.name
}

output "log" {
  value = "projects/sre-local/logs/${local.name}"
}
