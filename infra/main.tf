locals {
  suffix = random_string.unique.result
  tags   = { app = "titan-ready", "azd-env-name" = var.environment_name }
}

resource "random_string" "unique" {
  length  = 5
  special = false
  upper   = false
}

resource "azurerm_resource_group" "rg" {
  name     = "rg-titan-ready-${var.environment_name}"
  location = var.location
  tags     = local.tags
}

# Foundry resource: hosts models, agents, quotas and the security boundary (AI-103: plan and manage).
resource "azurerm_cognitive_account" "foundry" {
  name                       = "aif-titan-${local.suffix}"
  location                   = azurerm_resource_group.rg.location
  resource_group_name        = azurerm_resource_group.rg.name
  kind                       = "AIServices"
  sku_name                   = "S0"
  custom_subdomain_name      = "aif-titan-${local.suffix}"
  project_management_enabled = true
  local_auth_enabled         = false # keyless: Entra ID only, no API keys
  tags                       = local.tags

  identity {
    type = "SystemAssigned"
  }
}

# Foundry project: the workspace for agents, evaluations, files and connections.
resource "azurerm_cognitive_account_project" "project" {
  name                 = "titan-ready"
  cognitive_account_id = azurerm_cognitive_account.foundry.id
  location             = azurerm_resource_group.rg.location

  identity {
    type = "SystemAssigned"
  }
}

# Model deployment: Global Standard = pay per token, highest default quota (AI-103: choose a deployment type).
# capacity is in thousands of tokens per minute (TPM): 10 = 10K TPM, enough for dev.
resource "azurerm_cognitive_deployment" "chat" {
  name                 = "chat"
  cognitive_account_id = azurerm_cognitive_account.foundry.id

  model {
    format  = "OpenAI"
    name    = "gpt-4.1-mini"
    version = "2025-04-14"
  }

  sku {
    name     = "GlobalStandard"
    capacity = 10
  }
}
