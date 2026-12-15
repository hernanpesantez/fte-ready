output "resource_group_name" { value = azurerm_resource_group.rg.name }
output "foundry_name" { value = azurerm_cognitive_account.foundry.name }
output "foundry_project_name" { value = azurerm_cognitive_account_project.project.name }
output "chat_deployment_name" { value = azurerm_cognitive_deployment.chat.name }
