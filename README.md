# S3 - Tarea: Imagen de contenedor y despliegue controlado

## 1. Descripción del proyecto

Comercial Andina requiere establecer diferentes límites de pedidos para sus entornos de desarrollo y pruebas, sin necesidad de construir una imagen Docker independiente para cada entorno.

Para cumplir este requerimiento, se implementó la variable de entorno `LIMITE_PEDIDOS`, que permite configurar el límite de pedidos. Cuando no se proporciona esta variable, la aplicación utiliza un valor predeterminado según la versión ejecutada.

Adicionalmente, se implementó un mecanismo de recuperación que permite utilizar versiones anteriores de las imágenes publicadas en GitHub Container Registry (GHCR).

## 2. Versiones de la aplicación

Se generaron dos versiones de la aplicación:

| Versión | Límite predeterminado |
| :---: | :---: |
| 1.0 | 10 pedidos |
| 2.0 | 20 pedidos |

### Endpoint implementado

| Método | Ruta | Descripción |
| :---: | :--- | :--- |
| GET | `/pedidos/limite` | Devuelve el límite de pedidos configurado mediante `LIMITE_PEDIDOS` o el valor predeterminado de la versión. |

La variable de entorno tiene prioridad sobre el valor predeterminado de cada versión.

## 3. Publicación de imágenes en GHCR

Las imágenes Docker fueron construidas, verificadas y publicadas mediante GitHub Actions en GitHub Container Registry (GHCR).

`https://github.com/IsaiJSaransig/Saransig_Isai_Tarea3/actions/runs/50383329126`

### Imágenes publicadas

| Versión | Imagen | Digest |
| :---: | :--- | :--- |
| 1.0 | `ghcr.io/isaijsaransig/saransig_isai_tarea3:1.0` | `ghcr.io/isaijsaransig/saransig_isai_tarea3@sha256:81178308d52d52c4b821d9bb8691f60331edabda41ad0345e50f96a44af01e29` |
| 2.0 | `ghcr.io/isaijsaransig/saransig_isai_tarea3:2.0` | `ghcr.io/isaijsaransig/saransig_isai_tarea3@sha256:9cb5f943b7ab718cc2302f44bfe59ab86ef1991a4b300d61413bf35ed17c1ae6` |


## 4. Ejecución de contenedores

Se ejecutaron simultáneamente dos contenedores utilizando las imágenes publicadas en GHCR, asignando puertos diferentes para cada entorno.

### Configuración inicial

| Entorno | Versión | Variable `LIMITE_PEDIDOS` | Resultado esperado |
| :---: | :---: | :---: | :---: |
| Desarrollo (dev) | 2.0 | 5 | 5 pedidos |
| Pruebas (test) | 2.0 | No configurada | 20 pedidos |

En el entorno de desarrollo se configuró explícitamente el límite de 5 pedidos, mientras que en pruebas se utilizó el valor predeterminado de la versión 2.0.

### Verificación inicial

Se realizaron solicitudes HTTP al endpoint `/pedidos/limite` para comprobar los valores devueltos por cada contenedor.

| Entorno | Endpoint | Resultado |
| :---: | :--- | :---: |
| dev | `/pedidos/limite` | 5 pedidos |
| test | `/pedidos/limite` | 20 pedidos |

## 5. Recuperación de versión (Rollback)

Se realizó una recuperación de versión únicamente en el entorno de pruebas (test), reemplazando la imagen 2.0 por la imagen 1.0, previamente publicada en GHCR.

El entorno de desarrollo permaneció ejecutándose con la versión 2.0 y conservó su configuración original.

**La recuperación no requirió reconstruir la imagen ni modificar el entorno de desarrollo.**

### Resultados antes y después de la recuperación

| Escenario | Entorno | Versión | Configuración | Resultado |
| :--- | :---: | :---: | :--- | :---: |
| Inicial | dev | 2.0 | 5 pedidos | 5 pedidos |
| Inicial | test | 2.0 | Predeterminado | 20 pedidos |
| Recuperación | dev | 2.0 | 5 pedidos | 5 pedidos |
| Recuperación | test | 1.0 | Predeterminado | 10 pedidos |

### Verificación después de la recuperación

Se realizaron nuevamente solicitudes HTTP al endpoint `/pedidos/limite` para comprobar que:

- **Desarrollo (dev):** continuó utilizando la versión 2.0 y devolviendo un límite de 5 pedidos.
- **Pruebas (test):** recuperó la versión 1.0 y devolvió el límite predeterminado de 10 pedidos.
