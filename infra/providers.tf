# Subscription comes from ARM_SUBSCRIPTION_ID, never from code.
provider "azurerm" {
  features {}
  storage_use_azuread = true
}
