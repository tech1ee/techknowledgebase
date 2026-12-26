terraform {
  required_version = ">= 1.10, < 2.0"
}
variable "revision" {
  type    = string
  default = "v1"
}
variable "fixture_secret" {
  type      = string
  sensitive = true
  default   = "public-fixture-do-not-use"
}
resource "terraform_data" "release" {
  input = {
    revision = var.revision
    token    = var.fixture_secret
  }
}
output "release_id" {
  value = terraform_data.release.id
}
output "redacted" {
  value     = terraform_data.release.output.token
  sensitive = true
}
