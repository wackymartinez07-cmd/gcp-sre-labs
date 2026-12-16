resource "google_storage_bucket" "lab" {
  name          = local.name
  location      = "US"
  force_destroy = false
}

output "bucket" {
  value = google_storage_bucket.lab.name
}
