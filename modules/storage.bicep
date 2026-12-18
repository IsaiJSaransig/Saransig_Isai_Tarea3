@description('Nombre globalmente único de almacenamiento.')
param storageName string

@description('Ubicación Azure.')
param location string

@description('SKU de la cuenta.')
param skuName string

@description('Etiquetas operativas.')
param tags object

resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: storageName
  location: location
  kind: 'StorageV2'
  sku: {
    name: skuName
  }
  tags: tags
  properties: {
    supportsHttpsTrafficOnly: true
    minimumTlsVersion: 'TLS1_2'
    allowBlobPublicAccess: false
    accessTier: 'Hot'
  }
}

output storageAccountName string = storage.name
output storageAccountId string = storage.id
