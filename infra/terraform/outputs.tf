output "resource_group" {
  value = azurerm_resource_group.rg.name
}

output "subnet_id" {
  value = azurerm_subnet.workers.id
}

output "key_vault_uri" {
  value = azurerm_key_vault.kv.vault_uri
}

output "gallery_image_id" {
  value = azurerm_shared_image.worker.id
}

output "worker_identity_id" {
  value = azurerm_user_assigned_identity.worker.id
}

output "worker_identity_client_id" {
  value = azurerm_user_assigned_identity.worker.client_id
}
