resource "google_monitoring_notification_channel" "lab" {
  display_name = "${local.name}-email"
  type         = "email"
  enabled      = true
  force_delete = false
  labels = {
    email_address = "sre@example.invalid"
  }
}

resource "google_monitoring_alert_policy" "lab" {
  display_name          = "${local.name}-policy"
  combiner              = "OR"
  enabled               = true
  notification_channels = [google_monitoring_notification_channel.lab.name]

  conditions {
    display_name = "${local.name}-errors"
    condition_threshold {
      filter          = "metric.type=\"custom.googleapis.com/sre/error_count\" AND resource.type=\"global\""
      comparison      = "COMPARISON_GT"
      threshold_value = 0
      duration        = "60s"
    }
  }
}

output "channel" {
  value = google_monitoring_notification_channel.lab.name
}

output "policy" {
  value = google_monitoring_alert_policy.lab.name
}
