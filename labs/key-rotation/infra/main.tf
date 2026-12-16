resource "google_kms_key_ring" "lab" {
  name     = "${local.name}-ring"
  location = "us-central1"
}

resource "google_kms_crypto_key" "lab" {
  name     = "${local.name}-key"
  key_ring = google_kms_key_ring.lab.id
  purpose  = "ENCRYPT_DECRYPT"
}

output "key" {
  value = google_kms_crypto_key.lab.id
}
