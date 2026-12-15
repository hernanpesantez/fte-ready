# Keyless auth (AI-103: secure AI solutions). Role IDs from Learn, because Foundry role names are being renamed.
locals {
  foundry_user_role_id = "53ca6127-db72-4b80-b1b0-d745d6d5456d" # Foundry User (formerly Azure AI User)
}

data "azurerm_client_config" "current" {}

# User-assigned identity: outlives any one app, attachable to many resources.
resource "azurerm_user_assigned_identity" "app" {
  name                = "id-titan-ready"
  location            = azurerm_resource_group.rg.location
  resource_group_name = azurerm_resource_group.rg.name
  tags                = local.tags
}

resource "azurerm_role_assignment" "app_foundry_user" {
  scope              = azurerm_cognitive_account.foundry.id
  role_definition_id = "/subscriptions/${data.azurerm_client_config.current.subscription_id}/providers/Microsoft.Authorization/roleDefinitions/${local.foundry_user_role_id}"
  principal_id       = azurerm_user_assigned_identity.app.principal_id
  principal_type     = "ServicePrincipal"
}

resource "azurerm_role_assignment" "dev_foundry_user" {
  scope              = azurerm_cognitive_account.foundry.id
  role_definition_id = "/subscriptions/${data.azurerm_client_config.current.subscription_id}/providers/Microsoft.Authorization/roleDefinitions/${local.foundry_user_role_id}"
  principal_id       = data.azurerm_client_config.current.object_id
}

resource "azurerm_role_assignment" "project_foundry_user" {
  scope              = azurerm_cognitive_account.foundry.id
  role_definition_id = "/subscriptions/${data.azurerm_client_config.current.subscription_id}/providers/Microsoft.Authorization/roleDefinitions/${local.foundry_user_role_id}"
  principal_id       = azurerm_cognitive_account_project.project.identity[0].principal_id
  principal_type     = "ServicePrincipal"
}
