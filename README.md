# Tarea 3 — Integración continua, contenedores e infraestructura con Bicep

Este repositorio reúne una aplicación de ejemplo de pedidos, dos versiones de su imagen Docker y una plantilla de infraestructura como código. El workflow de GitHub Actions valida la infraestructura y la aplicación, comprueba los contenedores y prepara artefactos trazables. La publicación en GitHub Container Registry (GHCR) se realiza bajo las condiciones descritas más adelante.

## Cambios implementados

- **Infraestructura como código:** plantilla Bicep modular para crear una cuenta de almacenamiento StorageV2 con configuración segura, etiquetas y parámetros separados para `dev` y `test`.
- **Aplicación configurable:** endpoints de salud y límite de pedidos; sus respuestas dependen de variables de entorno.
- **Versiones de contenedor:** construcción y verificación de imágenes `1.0` y `2.0`, con límites predeterminados diferentes.
- **Integración continua:** compilación y lint de Bicep, validación de snapshots, pruebas Python, comprobación de disponibilidad del artefacto y pruebas Docker.
- **Trazabilidad e integridad:** los artefactos conservan el commit asociado y sumas SHA-256. La imagen publicada se recupera del artefacto que ya pasó las comprobaciones.
- **Modo de mantenimiento:** se puede probar que `/salud` responda `503` durante mantenimiento y que la verificación de entrega rechace ese escenario.

## Estructura

| Ruta | Propósito |
| --- | --- |
| `main.bicep` | Parámetros, validaciones, nombre de recurso, etiquetas, módulo y outputs. |
| `modules/storage.bicep` | Definición de la cuenta StorageV2 y sus propiedades de seguridad. |
| `params/dev.bicepparam`, `params/test.bicepparam` | Configuración de infraestructura por entorno. |
| `params/*.snapshot.json` | Snapshots de referencia generados para los parámetros de cada entorno. |
| `app/main.py` | Aplicación HTTP y lógica de estado, versión y límite de pedidos. |
| `tests/test_main.py` | Pruebas unitarias y de las rutas HTTP. |
| `Dockerfile` | Imagen Python y valores predeterminados de ejecución. |
| `.github/workflows/ci.yml` | Validaciones, pruebas, empaquetado y publicación condicional. |
| `.bicep-version` | Versión de Bicep usada por el workflow: `0.49.2`. |

## Infraestructura Bicep y valores por entorno

`main.bicep` tiene alcance de grupo de recursos y usa el módulo `modules/storage.bicep`. Los valores de los archivos de parámetros son:

| Parámetro | `dev` | `test` | Regla o valor predeterminado |
| --- | --- | --- | --- |
| `environment` | `dev` | `test` | Obligatorio; solo acepta `dev` o `test`. |
| `location` | Región del grupo de recursos | `eastus` | Si se omite, usa `resourceGroup().location`. |
| `resourcePrefix` | `stdevops` | `stdevops` | Predeterminado `stdevops`; longitud permitida de 3 a 10 caracteres. |
| `storageSku` | `Standard_ZRS` | `Standard_LRS` | Predeterminado `Standard_LRS`; también admite `Standard_GRS`. |

El nombre de la cuenta se genera mediante `resourcePrefix` y `uniqueString(resourceGroup().id, environment)`, por lo que es diferente para cada entorno y grupo de recursos. La plantilla asigna estas etiquetas: `proyecto=diplomado-devops`, `entorno=<environment>` y `responsable=equipo-estudiante`.

El módulo crea una cuenta `StorageV2` con HTTPS obligatorio, TLS mínimo `TLS1_2`, acceso público a blobs deshabilitado y nivel de acceso `Hot`. La plantilla entrega los outputs `storageAccountName` y `storageAccountId`.

Los snapshots incluidos son referencias de validación, no una confirmación de recursos desplegados. Se generaron con el contexto de ejemplo `eastus`, grupo `rg-udla-iac-demo` y una suscripción ficticia `00000000-0000-0000-0000-000000000000`; los nombres derivados no deben asumirse como los nombres de un despliegue real.

## Aplicación y variables de entorno

La aplicación escucha por defecto en el puerto `8080` y expone estas rutas:

| Ruta | Respuesta |
| --- | --- |
| `GET /` | JSON con aplicación, estado `activo` y versión; no cambia con el modo de mantenimiento. |
| `GET /salud` | `200` y estado `activo` normalmente; `503` y estado `mantenimiento` si el modo está activado. |
| `GET /pedidos/limite` | JSON con aplicación, versión y límite de pedidos como número. |
| Cualquier otra ruta | `404`. |

Variables de ejecución:

| Variable | Valor predeterminado | Efecto |
| --- | --- | --- |
| `PORT` | `8080` | Puerto HTTP de la aplicación. |
| `APP_VERSION` | `1.0` | Versión informada por las rutas y usada para elegir el límite predeterminado. |
| `LIMITE_PEDIDOS_DEFAULT` | Según la imagen: `10` para `1.0`, `20` para `2.0` | Límite configurado al construir la imagen si no se define un valor de ejecución. |
| `LIMITE_PEDIDOS` | No definida | Si se establece, sobrescribe `LIMITE_PEDIDOS_DEFAULT` y el límite asociado a la versión. |
| `MAINTENANCE_MODE` | `false` | Solo el valor `true`, ignorando mayúsculas y espacios alrededor, activa el estado de mantenimiento en `/salud`. |

La precedencia del límite es `LIMITE_PEDIDOS` → `LIMITE_PEDIDOS_DEFAULT` → valor de versión (`10` para `1.0`; `20` para `2.0`). Por ejemplo, `LIMITE_PEDIDOS=5` hace que ambas versiones devuelvan `5`.

Ejemplo de respuesta de `GET /pedidos/limite`:

```json
{
  "aplicacion": "portal-pedidos",
  "version": "2.0",
  "limite_pedidos": 20
}
```

La función auxiliar `estado_por_tiempo` clasifica tiempos de hasta `500` ms como `saludable`, tiempos mayores como `revisar` y rechaza valores negativos. Actualmente está cubierta por pruebas; no se expone como ruta HTTP.

## Versiones Docker

El pipeline construye las imágenes para `linux/amd64` con estos argumentos de construcción:

| Etiqueta local | `APP_VERSION` | `LIMITE_PEDIDOS_DEFAULT` |
| --- | --- | ---: |
| `portal-pedidos:1.0` | `1.0` | `10` |
| `portal-pedidos:2.0` | `2.0` | `20` |

La imagen parte de `python:3.12-slim`, escucha en el puerto `8080` y se ejecuta con el usuario no privilegiado `10001:10001`. El workflow comprueba `/salud`, el límite predeterminado de cada versión y el override `LIMITE_PEDIDOS=5`.

## Workflow de GitHub Actions

El workflow `.github/workflows/ci.yml` se ejecuta en `push` y `pull_request` dirigidos a `main`, o manualmente mediante `workflow_dispatch`.

1. **`validar_iac`:** instala Bicep `0.49.2`, compila y ejecuta el linter de `main.bicep`, compila los parámetros `dev` y `test`, valida ambos snapshots y publica los resultados de infraestructura con checksums.
2. **`probar_app`:** usa Python `3.12`, comprueba sintaxis, ejecuta `unittest` y empaqueta la aplicación con el commit y su checksum.
3. **`verificar_entrega`:** recupera el paquete validado y comprueba su checksum. Lo ejecuta sin volver a empaquetarlo y requiere que `/salud` responda HTTP `200` con estado `activo`.
4. **`preparar_artefacto`:** espera las validaciones de infraestructura y aplicación y la verificación de entrega; confirma que ambos artefactos correspondan al commit actual y publica la entrega con registro de commit y ejecución.
5. **`comprobar_imagen`:** construye y prueba ambas versiones Docker; exporta las imágenes verificadas como artefactos, con ID, versión, commit y checksum.
6. **`publicar_imagen`:** publica las imágenes verificadas como `ghcr.io/isaijsaransig/saransig_isai_tarea3:1.0` y `:2.0`. Se ejecuta automáticamente en un `push` a `main`. En ejecución manual requiere `publicar_imagen=true` y la rama `main` o `demo/version-candidata`. Guarda las referencias por digest como artefacto.

Los artefactos de infraestructura y aplicación tienen retención de 7 días; las imágenes Docker comprobadas, 1 día; y las referencias de publicación, 7 días. La publicación no forma parte del flujo normal de `pull_request`.

### Opciones de ejecución manual

| Input | Tipo | Opciones/valor inicial | Uso |
| --- | --- | --- | --- |
| `maintenance_mode` | Selección | `false` (inicial); `true` o `false` | Define `MAINTENANCE_MODE` en la verificación de entrega. Con `true`, `/salud` devuelve `503` y la entrega no se prepara. |
| `publicar_imagen` | Booleano | `false` | Solicita publicar las imágenes en GHCR cuando además se cumple la condición de rama. |

En eventos distintos de `workflow_dispatch`, la verificación de entrega usa `MAINTENANCE_MODE=false`.

## Pruebas locales

Requiere Python 3.12 para reproducir el entorno del workflow:

```powershell
python -m compileall -q app
python -m unittest discover -s tests -v
```

Con Azure CLI y Bicep instalados, también se pueden ejecutar las validaciones locales:

```powershell
az bicep version
az bicep build --file main.bicep
az bicep lint --file main.bicep
az bicep build-params --file params/dev.bicepparam
az bicep build-params --file params/test.bicepparam
```

La compilación y el lint no requieren desplegar recursos y no verifican permisos o disponibilidad de una suscripción.

## Despliegue en Azure

El despliegue requiere acceso autorizado a una suscripción y a un grupo de recursos. Si se usa un laboratorio académico, seguir sus instrucciones y utilizar únicamente los recursos asignados. Reemplazar `<RG_LAB>` por el grupo autorizado:

```powershell
az account show --output table
az deployment group validate --resource-group <RG_LAB> --parameters params/dev.bicepparam
az deployment group what-if --resource-group <RG_LAB> --parameters params/dev.bicepparam
az deployment group create --resource-group <RG_LAB> --parameters params/dev.bicepparam
```

Para el entorno de pruebas, sustituir `params/dev.bicepparam` por `params/test.bicepparam` únicamente si el entorno lo permite. `what-if` es una predicción, no reemplaza la validación del despliegue. El despliegue consume recursos; eliminar recursos solo conforme a la política del entorno y sin borrar un grupo completo sin autorización.

## Referencias

- [Introducción a Bicep](https://learn.microsoft.com/es-es/azure/azure-resource-manager/bicep/overview)
- [Módulos Bicep](https://learn.microsoft.com/es-es/azure/azure-resource-manager/bicep/modules)
- [Archivos de parámetros Bicep](https://learn.microsoft.com/es-es/azure/azure-resource-manager/bicep/parameter-files)
- [CLI de Bicep](https://learn.microsoft.com/es-es/azure/azure-resource-manager/bicep/bicep-cli)
- [What-if de Azure Resource Manager](https://learn.microsoft.com/es-es/azure/azure-resource-manager/bicep/deploy-what-if)
