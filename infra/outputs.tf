output "resource_group_name" { value = azurerm_resource_group.rg.name }
output "foundry_name" { value = azurerm_cognitive_account.foundry.name }
output "foundry_project_name" { value = azurerm_cognitive_account_project.project.name }
output "chat_deployment_name" { value = azurerm_cognitive_deployment.chat.name }
output "app_identity_client_id" { value = azurerm_user_assigned_identity.app.client_id }
output "foundry_project_endpoint" {
  value = "https://${azurerm_cognitive_account.foundry.custom_subdomain_name}.services.ai.azure.com/api/projects/${azurerm_cognitive_account_project.project.name}"
}
