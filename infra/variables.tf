variable "environment_name" {
  description = "Short name for this deployment, used in resource names (for example dev)."
  type        = string
}

variable "location" {
  description = "Azure region. Pick one from the README's Supported regions list."
  type        = string
}
