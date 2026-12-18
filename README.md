# Semana 1 — Infraestructura reproducible con Bicep

Ejemplo didáctico original de apoyo a los **tres materiales propios** y la **Tarea 1** de la asignatura *Automatización y Entrega Continua en la Nube*. Mantiene el código en GitHub gratuito y utiliza **exclusivamente el entorno autorizado del laboratorio AZ-400** para operaciones de Azure.

## Estructura

- `main.bicep`: parámetros, validación de entornos, nombre estable, etiquetas y módulo reutilizable.
- `modules/storage.bicep`: cuenta StorageV2 de ejemplo con HTTPS y TLS mínimo.
- `params/dev.bicepparam` y `params/test.bicepparam`: dos configuraciones de entorno.
- `app/`: portal Python y ruta de salud configurable mediante `MAINTENANCE_MODE`.
- `tests/`: pruebas automatizadas de la aplicación.
- `.github/workflows/ci.yml`: pruebas, construcción de ambas imágenes, comprobación HTTP y publicación en GHCR.

## Versiones y límite de pedidos

`GET /pedidos/limite` devuelve la versión ejecutada y el límite como un número. La variable `LIMITE_PEDIDOS` prevalece sobre el límite incluido en cada imagen. La ruta `GET /salud` conserva su comportamiento existente; el modo de mantenimiento está desactivado por defecto.

| Imagen | Versión | Límite predeterminado |
| --- | --- | ---: |
| `ghcr.io/isaijsaransig/saransig_isai_tarea3:1.0` | 1.0 | 10 |
| `ghcr.io/isaijsaransig/saransig_isai_tarea3:2.0` | 2.0 | 20 |

El pipeline construye las dos versiones, verifica `/salud` y `/pedidos/limite` (incluyendo la prioridad de `LIMITE_PEDIDOS=5`) y publica las mismas imágenes verificadas en GHCR. Las referencias inmutables de publicación son:

| Versión | Digest GHCR |
| --- | --- |
| 1.0 | Pendiente de la ejecución de publicación |
| 2.0 | Pendiente de la ejecución de publicación |

## Desarrollo, pruebas y recuperación

Los contenedores usan el mismo artefacto 2.0 con límites diferentes; recuperar `test` significa ejecutar la imagen anterior 1.0, sin reconstrucción y sin cambiar `dev`.

| Escenario | Desarrollo (`dev`) | Pruebas (`test`) |
| --- | --- | --- |
| Inicial | v2.0 — 5 pedidos (configurado) | v2.0 — 20 pedidos (predeterminado) |
| Recuperación | v2.0 — 5 pedidos (sin cambios) | v1.0 — 10 pedidos (predeterminado) |

Las ejecuciones de construcción y publicación están disponibles en [GitHub Actions](https://github.com/IsaiJSaransig/Saransig_Isai_Tarea3/actions/workflows/ci.yml).

## Modo de mantenimiento y comprobación de entrega

La ruta `GET /salud` responde HTTP 200 con estado `activo` cuando `MAINTENANCE_MODE` es `false` o no está definida. Con `MAINTENANCE_MODE=true`, responde HTTP 503 con estado `mantenimiento`. Las pruebas automatizadas verifican los tres casos.

El workflow ejecuta las pruebas y publica el paquete de la aplicación. Un job posterior recupera ese mismo artefacto, lo ejecuta y exige HTTP 200 con estado `activo` antes de preparar la entrega. En una ejecución manual (`workflow_dispatch`) se puede seleccionar `true` o `false` para comprobar los dos escenarios.

Las pruebas unitarias pueden ser satisfactorias con el mantenimiento activado porque prueban que ambas respuestas configuradas son correctas; no exigen que el servicio esté disponible para usuarios en todo momento. La comprobación de entrega es distinta: exige que el artefacto esté disponible para autorizar su publicación, por lo que falla con HTTP 503 mientras el mantenimiento esté activado.

## Prerrequisitos

1. Git y cuenta gratuita GitHub para versionar el código.
2. VS Code con extensión Bicep y Azure CLI con Bicep habilitado (o las herramientas disponibles en el laboratorio).
3. Acceso **asignado por la UDLA** al laboratorio AZ-400 «Deployments using Azure Bicep templates». Los estudiantes no necesitan una suscripción personal.

## Comprobación local (sin crear recursos)

```bash
az bicep version
az bicep build --file main.bicep
az bicep lint --file main.bicep
az bicep build-params --file params/dev.bicepparam
```

> `build` y `lint` son comprobaciones locales. No prueban permisos ni existencia del grupo de recursos.

## Comprobación y ejecución en laboratorio autorizado

Reemplazar **`<RG_LAB>`** por el grupo de recursos asignado. Ejecutar solo cuando el laboratorio esté disponible y según sus instrucciones.

```bash
az account show --output table
az deployment group validate --resource-group <RG_LAB> --parameters params/dev.bicepparam
az deployment group what-if --resource-group <RG_LAB> --parameters params/dev.bicepparam
az deployment group create --resource-group <RG_LAB> --parameters params/dev.bicepparam
```

Para pruebas repetir con `params/test.bicepparam`, únicamente si el entorno de laboratorio lo permite. Guardar evidencias de compilación, linter, `what-if`, despliegue y nombre final del recurso. Repetir `what-if` para observar si existen cambios previstos.

**Precauciones:** `what-if` presenta una predicción y puede generar falsos positivos; no sustituye la validación final. El despliegue consume recursos del laboratorio. Eliminar recursos **solo** siguiendo la política/instrucciones del laboratorio, nunca borrar el grupo de recursos completo sin autorización.

## Referencias

- Qué es Bicep: https://learn.microsoft.com/es-es/azure/azure-resource-manager/bicep/overview
- Módulos: https://learn.microsoft.com/es-es/azure/azure-resource-manager/bicep/modules
- Parámetros: https://learn.microsoft.com/es-es/azure/azure-resource-manager/bicep/parameter-files
- CLI: https://learn.microsoft.com/es-es/azure/azure-resource-manager/bicep/bicep-cli
- What-if: https://learn.microsoft.com/es-es/azure/azure-resource-manager/bicep/deploy-what-if
