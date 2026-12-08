# Inventory Service
## Especificación de requisitos de software (SRS)

**Versión:** 1.0  
**Fecha:** Diciembre de 2026  
**Estado:** Propuesta inicial  
**Tecnología principal:** Python + FastAPI

---

# 1. Introducción

## 1.1. Propósito

El objetivo de este proyecto es desarrollar un servicio backend de gestión de inventario para una plataforma de comercio electrónico distribuida.

El proyecto tiene una doble finalidad:

1. Construir un servicio de inventario funcional, mantenible y preparado para ejecutarse en un entorno productivo.
2. Aprender progresivamente las técnicas, herramientas, patrones y prácticas habituales del desarrollo backend profesional con Python.

El desarrollo se realizará de manera incremental. Cada etapa introducirá nuevos requisitos técnicos y funcionales sobre una aplicación existente, evitando implementar desde el principio complejidades que todavía no sean necesarias.

## 1.2. Alcance

Inventory Service será responsable de gestionar las existencias de los productos comercializados por una plataforma de comercio electrónico.

Sus responsabilidades principales serán:

- Gestionar los registros de inventario.
- Consultar las existencias disponibles.
- Registrar entradas y salidas de mercancía.
- Reservar unidades para pedidos.
- Confirmar o cancelar reservas.
- Mantener un historial de movimientos.
- Detectar situaciones de stock bajo.
- Comunicar los cambios relevantes a otros servicios.

El servicio no será responsable de gestionar:

- La información comercial de los productos (descripción, imágenes, categorías, precios, etc.).
- Los clientes y sus cuentas.
- Los pedidos y sus estados.
- Los pagos.
- Los envíos y la logística.

Estas responsabilidades corresponderán a otros servicios del sistema.

## 1.3. Público objetivo

El servicio será consumido por:

- Otros servicios backend de la plataforma.
- Aplicaciones administrativas.
- Herramientas internas de gestión.
- Clientes autorizados para consultar información de inventario.

No se contempla desarrollar una interfaz gráfica como parte de este proyecto.

---

# 2. Contexto arquitectónico

## 2.1. Sistema distribuido

Inventory Service formará parte de una plataforma de comercio electrónico compuesta por diferentes servicios independientes.

Arquitectura conceptual:

```text
                    API Gateway
                         |
          +--------------+--------------+
          |              |              |
     Catalog         Ordering       Inventory
     Service         Service         Service
          |              |              |
          |              +--------------+
          |                     |
          |                RabbitMQ
          |                     |
          +-------------- Notification
                                Service
```

La representación es conceptual. Los servicios podrán comunicarse mediante HTTP o mensajería asíncrona según el caso de uso.

## 2.2. Responsabilidades de los servicios

**Catalog Service**

Gestiona la información comercial de los productos.

**Ordering Service**

Gestiona los pedidos y coordina las operaciones necesarias para su tramitación.

**Inventory Service**

Gestiona las existencias, reservas y movimientos de inventario.

**Notification Service**

Procesa eventos y genera notificaciones para los usuarios o sistemas interesados.

## 2.3. Principios de integración

- Cada servicio será propietario de sus datos.
- Inventory Service tendrá su propia base de datos.
- Ningún otro servicio accederá directamente a sus tablas.
- La comunicación síncrona se realizará mediante API REST.
- La comunicación asíncrona se realizará mediante RabbitMQ.
- Los eventos publicados no deberán depender de detalles internos de implementación.
- No se exigirá consistencia distribuida inmediata entre todos los servicios.

---

# 3. Dominio funcional

## 3.1. Conceptos principales

El dominio de Inventory Service estará formado por los siguientes conceptos:

### ProductStock

Representa el registro de inventario de un producto.

Atributos:

| Campo | Descripción |
|---|---|
| Id | Identificador del registro |
| ProductId | Identificador externo del producto |
| QuantityOnHand | Unidades físicas disponibles en inventario |
| QuantityReserved | Unidades comprometidas mediante reservas |
| MinimumStock | Umbral mínimo de existencias |
| CreatedAt | Fecha de creación |
| UpdatedAt | Fecha de última modificación |
| Version | Versión del registro para control de concurrencia |

La cantidad disponible se calculará mediante:

`QuantityAvailable = QuantityOnHand - QuantityReserved`

### StockReservation

Representa una reserva de existencias asociada a un pedido.

Atributos:

| Campo | Descripción |
|---|---|
| Id | Identificador de la reserva |
| OrderId | Identificador externo del pedido |
| Status | Estado de la reserva |
| CreatedAt | Fecha de creación |
| ExpiresAt | Fecha de expiración |
| ConfirmedAt | Fecha de confirmación |
| CancelledAt | Fecha de cancelación |

Estados posibles:

- Pending: reserva pendiente.
- Confirmed: reserva confirmada.
- Cancelled: reserva cancelada.
- Expired: reserva caducada.

Una reserva contendrá una o varias líneas.

### StockReservationItem

Representa cada producto incluido en una reserva.

| Campo | Descripción |
|---|---|
| Id | Identificador |
| ReservationId | Reserva asociada |
| ProductId | Producto |
| Quantity | Cantidad reservada |

### StockMovement

Representa un movimiento de inventario.

Atributos:

| Campo | Descripción |
|---|---|
| Id | Identificador |
| ProductId | Producto afectado |
| MovementType | Tipo de movimiento |
| Quantity | Cantidad |
| ReferenceId | Referencia externa opcional |
| Reason | Motivo del movimiento |
| CreatedAt | Fecha del movimiento |
| CreatedBy | Usuario o sistema responsable |

Tipos de movimiento:

- InitialStock.
- StockIncrease.
- StockDecrease.
- ReservationConfirmed.
- ReservationCancelled.
- InventoryAdjustment.

Los movimientos constituirán un historial de auditoría. No podrán modificarse ni eliminarse mediante las operaciones ordinarias de la API.

### OutboxMessage

Representa un evento pendiente de publicación en el sistema de mensajería.

| Campo | Descripción |
|---|---|
| Id | Identificador |
| EventType | Tipo de evento |
| Payload | Contenido del evento |
| CreatedAt | Fecha de creación |
| PublishedAt | Fecha de publicación |
| RetryCount | Número de intentos |
| Status | Estado de publicación |

Su finalidad será implementar el patrón Transactional Outbox.

---

# 4. Requisitos funcionales

## RF-01. Gestión de inventario

El sistema permitirá registrar un producto en el inventario.

Cada producto tendrá un único registro de inventario.

No será responsabilidad de Inventory Service comprobar que el producto existe en Catalog Service durante cada operación. La validación de referencias externas se realizará mediante mecanismos de integración cuando sea necesario.

El sistema permitirá:

- Registrar un producto.
- Consultar su inventario.
- Consultar todos los registros de inventario.
- Modificar el umbral mínimo de existencias.
- Consultar la cantidad física, reservada y disponible.

No se permitirá modificar directamente las cantidades mediante una actualización genérica del registro. Las variaciones deberán realizarse mediante operaciones de movimiento o reserva.

## RF-02. Gestión de movimientos

El sistema permitirá registrar entradas y salidas de inventario.

Cada movimiento deberá:

- Estar asociado a un producto existente en el inventario.
- Tener una cantidad positiva.
- Identificar el tipo de movimiento.
- Registrar su fecha.
- Mantener información de auditoría.

Las entradas incrementarán las existencias físicas.

Las salidas disminuirán las existencias físicas, siempre que no comprometan las cantidades reservadas.

El sistema impedirá que las existencias físicas sean inferiores a las cantidades reservadas.

## RF-03. Consulta de disponibilidad

El sistema permitirá consultar la disponibilidad de un producto.

La respuesta incluirá:

- Identificador del producto.
- Cantidad física.
- Cantidad reservada.
- Cantidad disponible.
- Indicador de stock bajo.

También permitirá consultar la disponibilidad de varios productos en una misma petición.

## RF-04. Reserva de existencias

El sistema permitirá reservar una o varias líneas de inventario para un pedido.

La operación deberá:

1. Recibir el identificador del pedido.
2. Recibir los productos y cantidades solicitadas.
3. Comprobar la disponibilidad de todos los productos.
4. Verificar que la reserva no existe previamente para ese pedido.
5. Incrementar las cantidades reservadas.
6. Crear el registro de reserva y sus líneas.
7. Confirmar toda la operación dentro de una única transacción.

La reserva será atómica: o se reservan todos los productos solicitados o no se reserva ninguno.

Si no existe disponibilidad suficiente para alguno de ellos, la operación será rechazada sin modificar el inventario.

Las reservas tendrán una duración configurable.

## RF-05. Confirmación de reservas

El sistema permitirá confirmar una reserva pendiente.

La confirmación:

- Disminuirá las existencias físicas.
- Liberará las cantidades reservadas.
- Cambiará el estado de la reserva a Confirmed.
- Registrará los movimientos correspondientes.
- Publicará un evento de confirmación.

Todas estas operaciones deberán ejecutarse de manera transaccional.

Una reserva confirmada no podrá confirmarse de nuevo.

## RF-06. Cancelación de reservas

El sistema permitirá cancelar una reserva pendiente.

La cancelación:

- Liberará las cantidades reservadas.
- Cambiará el estado a Cancelled.
- Registrará la operación.
- Publicará un evento de cancelación.

No se permitirá cancelar una reserva confirmada mediante esta operación.

## RF-07. Expiración de reservas

El sistema deberá permitir la expiración automática de reservas que hayan superado su fecha límite.

La expiración:

- Liberará las cantidades reservadas.
- Cambiará el estado a Expired.
- Registrará la operación.
- Publicará el correspondiente evento.

La ejecución de este proceso será periódica y configurable.

La operación deberá ser idempotente para evitar liberar dos veces las mismas existencias.

## RF-08. Gestión de stock bajo

El sistema identificará los productos cuyo stock disponible sea inferior o igual al umbral mínimo configurado.

Se generará un evento cuando un producto entre en situación de stock bajo.

Se evitará publicar repetidamente el mismo evento mientras el producto permanezca en esa situación.

También se publicará un evento cuando el producto recupere un nivel de existencias superior al umbral.

## RF-09. Historial de movimientos

El sistema permitirá consultar el historial de movimientos de un producto.

La consulta admitirá:

- Paginación.
- Ordenación por fecha.
- Filtrado por tipo de movimiento.
- Filtrado por intervalo temporal.

Los movimientos serán inmutables.

## RF-10. Integración con otros servicios

El sistema expondrá una API REST para que otros servicios puedan consultar y modificar el inventario.

También publicará eventos de dominio e integración mediante RabbitMQ.

Los eventos iniciales serán:

- `InventoryItemCreated`
- `StockIncreased`
- `StockDecreased`
- `StockReserved`
- `StockReservationConfirmed`
- `StockReservationCancelled`
- `StockReservationExpired`
- `LowStockDetected`
- `StockLevelRecovered`

El sistema deberá garantizar que los eventos publicados correspondan a operaciones confirmadas en la base de datos.

---

# 5. Reglas de negocio

Las siguientes reglas serán obligatorias independientemente de cómo se invoquen las operaciones.

**RN-01. Existencias no negativas**

La cantidad física nunca podrá ser negativa.

**RN-02. Reservas no superiores a las existencias**

La cantidad reservada nunca podrá superar la cantidad física.

**RN-03. Disponibilidad**

La disponibilidad será siempre:

`QuantityAvailable = QuantityOnHand - QuantityReserved`

**RN-04. Reservas atómicas**

Una reserva con varias líneas deberá ejecutarse completamente o no ejecutarse.

**RN-05. Identificación de pedidos**

No podrá existir más de una reserva activa o completada para el mismo pedido.

**RN-06. Idempotencia**

Las operaciones susceptibles de recibir reintentos deberán disponer de mecanismos de idempotencia.

Se utilizarán claves de idempotencia para las operaciones críticas que puedan repetirse por problemas de comunicación.

**RN-07. Estados terminales**

Las reservas confirmadas, canceladas o expiradas no podrán volver a un estado pendiente.

**RN-08. Inmutabilidad del historial**

Los movimientos de inventario no podrán modificarse ni eliminarse mediante la API.

**RN-09. Integridad transaccional**

Las modificaciones de inventario, las reservas, los movimientos y los registros Outbox correspondientes deberán confirmarse o revertirse conjuntamente.

**RN-10. Concurrencia**

El sistema deberá impedir que dos solicitudes concurrentes reserven las mismas unidades disponibles.

La solución podrá utilizar bloqueos de filas, actualizaciones condicionales o mecanismos de control optimista, justificando la decisión arquitectónica.

---

# 6. API REST

## 6.1. Convenciones

La API estará versionada.

Prefijo inicial:

`/api/v1`

Se utilizarán:

- JSON como formato de intercambio.
- Métodos HTTP según su semántica.
- Códigos de estado HTTP apropiados.
- Validación de entrada mediante Pydantic.
- Respuestas de error con estructura homogénea.
- Paginación para colecciones.
- Documentación OpenAPI.

## 6.2. Endpoints de inventario

| Método | Endpoint | Descripción |
|---|---|---|
| POST | /inventory | Registrar inventario |
| GET | /inventory | Listar inventario |
| GET | /inventory/{product_id} | Consultar inventario |
| GET | /inventory/{product_id}/availability | Consultar disponibilidad |
| POST | /inventory/availability | Consultar disponibilidad múltiple |
| PATCH | /inventory/{product_id}/settings | Modificar configuración |

## 6.3. Endpoints de movimientos

| Método | Endpoint | Descripción |
|---|---|---|
| POST | /inventory/{product_id}/movements | Registrar movimiento |
| GET | /inventory/{product_id}/movements | Consultar historial |

## 6.4. Endpoints de reservas

| Método | Endpoint | Descripción |
|---|---|---|
| POST | /reservations | Crear reserva |
| GET | /reservations/{reservation_id} | Consultar reserva |
| POST | /reservations/{reservation_id}/confirm | Confirmar reserva |
| POST | /reservations/{reservation_id}/cancel | Cancelar reserva |

La expiración será gestionada internamente mediante un proceso periódico, sin necesidad de que un cliente invoque directamente una operación de expiración.

## 6.5. Ejemplo de creación de reserva

Petición:

```http
POST /api/v1/reservations
Content-Type: application/json
Idempotency-Key: 7f83a...
```

```json
{
  "order_id": "ORD-10025",
  "items": [
    {
      "product_id": "PROD-001",
      "quantity": 2
    },
    {
      "product_id": "PROD-002",
      "quantity": 1
    }
  ]
}
```

Respuesta:

```json
{
  "id": "RES-001",
  "order_id": "ORD-10025",
  "status": "pending",
  "expires_at": "2026-12-08T18:00:00Z",
  "items": [
    {
      "product_id": "PROD-001",
      "quantity": 2
    },
    {
      "product_id": "PROD-002",
      "quantity": 1
    }
  ]
}
```

## 6.6. Gestión de errores

Se utilizarán códigos HTTP coherentes:

| Código | Situación |
|---|---|
| 200 | Operación correcta |
| 201 | Recurso creado |
| 204 | Operación correcta sin contenido |
| 400 | Petición incorrecta |
| 401 | No autenticado |
| 403 | Sin permisos |
| 404 | Recurso inexistente |
| 409 | Conflicto de negocio o concurrencia |
| 422 | Error de validación |
| 500 | Error interno |

Las respuestas de error tendrán un formato homogéneo, preferiblemente siguiendo RFC 9457 (Problem Details for HTTP APIs).

No se expondrán excepciones internas ni información sensible.

---

# 7. Arquitectura de aplicación

## 7.1. Principios arquitectónicos

La aplicación evolucionará hacia una arquitectura basada en separación de responsabilidades, inspirada en Clean Architecture y arquitectura hexagonal.

Se establecerán cuatro áreas principales:

**Presentation / API**

Responsable de:

- Endpoints HTTP.
- Modelos de entrada y salida.
- Validación de peticiones.
- Conversión de errores a respuestas HTTP.
- Autenticación y autorización en la capa de entrada.

**Application**

Responsable de:

- Casos de uso.
- Coordinación de operaciones.
- Transacciones.
- Interfaces de los servicios externos.
- Orquestación de la lógica de aplicación.

**Domain**

Responsable de:

- Entidades.
- Objetos de valor.
- Reglas de negocio.
- Servicios de dominio.
- Eventos de dominio.
- Invariantes.

No dependerá de FastAPI, SQLAlchemy ni otras tecnologías de infraestructura.

**Infrastructure**

Responsable de:

- Persistencia.
- Implementaciones de repositorios.
- SQLAlchemy.
- RabbitMQ.
- Publicación de eventos.
- Integraciones externas.
- Configuración de recursos técnicos.

## 7.2. Organización orientativa

```text
inventory-service/
│
├── src/
│   └── inventory_service/
│       │
│       ├── api/
│       │   ├── routes/
│       │   ├── schemas/
│       │   ├── dependencies.py
│       │   └── error_handlers.py
│       │
│       ├── application/
│       │   ├── commands/
│       │   ├── queries/
│       │   ├── handlers/
│       │   ├── interfaces/
│       │   └── services/
│       │
│       ├── domain/
│       │   ├── entities/
│       │   ├── value_objects/
│       │   ├── events/
│       │   ├── exceptions/
│       │   └── services/
│       │
│       ├── infrastructure/
│       │   ├── persistence/
│       │   ├── messaging/
│       │   └── configuration/
│       │
│       ├── workers/
│       │
│       ├── config.py
│       └── main.py
│
├── tests/
│   ├── unit/
│   ├── integration/
│   └── e2e/
│
├── migrations/
├── scripts/
├── pyproject.toml
├── Dockerfile
├── compose.yaml
├── README.md
└── .env.example
```

Esta estructura es orientativa. Se irá construyendo a medida que aparezcan necesidades reales.

## 7.3. Patrones de diseño

Se estudiará e implementará progresivamente:

- Dependency Injection.
- Repository.
- Unit of Work.
- Data Transfer Object.
- Factory, cuando esté justificado.
- Strategy, cuando existan comportamientos intercambiables.
- Domain Events.
- CQRS ligero para separar operaciones de consulta y modificación.
- Transactional Outbox.
- Idempotent Consumer.
- Retry y Dead Letter Queue.

No será obligatorio implementar todos los patrones mediante abstracciones explícitas. Se priorizará la simplicidad y la adecuación al problema.

---

# 8. Persistencia

## 8.1. Base de datos

Se utilizará PostgreSQL.

Cada servicio tendrá su propia base de datos lógica y será responsable de su esquema.

## 8.2. Acceso a datos

Se utilizará SQLAlchemy 2.x.

Se estudiarán:

- ORM.
- SQL explícito cuando sea conveniente.
- Sesiones síncronas y asíncronas.
- Gestión del ciclo de vida de las sesiones.
- Transacciones.
- Control de concurrencia.
- Pooling de conexiones.

Se utilizará Alembic para gestionar las migraciones.

## 8.3. Integridad

Se implementarán restricciones de base de datos para garantizar las invariantes fundamentales:

- Cantidades no negativas.
- Unicidad de ProductId.
- Integridad referencial.
- Unicidad de las claves de idempotencia.
- Integridad de las reservas y sus líneas.

Las reglas críticas no dependerán exclusivamente de validaciones realizadas en Python.

---

# 9. Seguridad

## 9.1. Autenticación

Se incorporará autenticación basada en OAuth 2.0 y OpenID Connect.

Keycloak actuará como proveedor de identidad.

Los clientes se autenticarán mediante tokens JWT.

Se validarán:

- Firma.
- Emisor (issuer).
- Audiencia (audience).
- Expiración.
- Permisos y claims relevantes.

## 9.2. Autorización

Se establecerá un modelo de permisos basado en roles y scopes.

Roles iniciales:

| Rol | Permisos |
|---|---|
| inventory-reader | Consultar inventario y disponibilidad |
| inventory-manager | Gestionar existencias y movimientos |
| order-service | Crear, confirmar y cancelar reservas |
| inventory-admin | Acceso administrativo completo |

Los permisos se comprobarán en el servidor.

La autenticación no implicará automáticamente autorización.

## 9.3. Protección adicional

- Gestión segura de secretos.
- No almacenar contraseñas ni tokens en logs.
- Validación de todas las entradas.
- Restricción de CORS según el entorno.
- Configuración segura de las comunicaciones.
- Protección de documentación y endpoints administrativos cuando corresponda.

---

# 10. Mensajería e integración asíncrona

## 10.1. Broker

Se utilizará RabbitMQ.

Los servicios podrán intercambiar eventos sin necesidad de conocerse directamente.

## 10.2. Publicación de eventos

Se implementará Transactional Outbox.

La operación de negocio y el registro del evento deberán almacenarse en una misma transacción de base de datos.

Un proceso independiente se encargará de publicar los mensajes pendientes.

## 10.3. Consumo de eventos

Se estudiarán:

- Exchanges.
- Queues.
- Routing keys.
- ACK y NACK.
- Reintentos.
- Dead Letter Exchanges.
- Mensajes persistentes.
- Idempotencia de consumidores.

## 10.4. Contrato de eventos

Los eventos tendrán un sobre común:

```json
{
  "event_id": "UUID",
  "event_type": "StockReserved",
  "occurred_at": "2026-12-08T17:00:00Z",
  "version": 1,
  "correlation_id": "UUID",
  "causation_id": "UUID",
  "data": {
    "reservation_id": "RES-001",
    "order_id": "ORD-10025",
    "items": [
      {
        "product_id": "PROD-001",
        "quantity": 2
      }
    ]
  }
}
```

Los eventos deberán tener un contrato estable y versionado.

No se publicarán entidades de dominio ni modelos ORM directamente.

---

# 11. Testing

Se desarrollará una estrategia de pruebas en diferentes niveles.

## 11.1. Unit Testing

Se probarán:

- Entidades.
- Objetos de valor.
- Reglas de negocio.
- Servicios de dominio.
- Casos de uso.

Estas pruebas no dependerán de PostgreSQL, RabbitMQ ni de otros servicios externos.

## 11.2. Integration Testing

Se probarán:

- Repositorios.
- Consultas SQL.
- Transacciones.
- Migraciones.
- Integración con RabbitMQ.
- Publicación y consumo de eventos.

Se utilizarán recursos aislados para las pruebas.

## 11.3. API Testing

Se probarán:

- Endpoints.
- Validación de peticiones.
- Códigos HTTP.
- Respuestas.
- Autenticación.
- Autorización.
- Tratamiento de errores.

Se utilizarán Pytest y HTTPX.

## 11.4. End-to-End Testing

Se comprobarán escenarios completos, incluyendo:

- Registro de inventario.
- Entrada de mercancía.
- Reserva de existencias.
- Confirmación.
- Cancelación.
- Expiración.
- Publicación de eventos.

## 11.5. Calidad de código

Se incorporarán herramientas de:

- Formateo.
- Análisis estático.
- Comprobación de tipos.
- Detección de problemas de estilo.
- Cobertura de pruebas.

Se priorizará la calidad de las pruebas sobre la consecución de un porcentaje de cobertura arbitrario.

---

# 12. Observabilidad

## 12.1. Logging

Se implementará logging estructurado.

Los registros deberán incluir, cuando corresponda:

- Timestamp.
- Nivel.
- Servicio.
- Entorno.
- Trace ID.
- Correlation ID.
- Operación.
- Resultado.

No se registrarán credenciales, tokens ni información sensible.

## 12.2. Métricas

Se expondrán métricas mediante Prometheus.

Algunas métricas de negocio y técnicas:

- Número de reservas creadas.
- Número de reservas rechazadas.
- Reservas expiradas.
- Productos con stock bajo.
- Duración de las operaciones.
- Errores HTTP.
- Consumo de mensajes.
- Mensajes pendientes.
- Reintentos de publicación.

## 12.3. Trazabilidad distribuida

Se utilizará OpenTelemetry para instrumentar:

- Peticiones HTTP.
- Consultas a PostgreSQL.
- Publicación y consumo de mensajes.
- Llamadas entre servicios.

Se podrán seguir operaciones completas desde el API Gateway hasta los servicios implicados.

## 12.4. Visualización

Se utilizará Grafana para construir dashboards.

Se estudiará la integración con:

- Prometheus.
- Loki.
- Tempo.

## 12.5. Health Checks

Se implementarán:

- Liveness: indica si el proceso está vivo.
- Readiness: indica si el servicio puede aceptar tráfico.
- Comprobaciones de dependencias cuando corresponda.

La indisponibilidad temporal de un servicio externo no deberá provocar necesariamente que el proceso completo termine.

---

# 13. Configuración y empaquetado

## 13.1. Gestión de configuración

Se utilizará configuración tipada mediante Pydantic Settings.

Se diferenciarán los entornos:

- Development.
- Testing.
- Production.

Los valores sensibles no se almacenarán en el repositorio.

Se incluirá un archivo `.env.example` con las variables necesarias.

## 13.2. Gestión de dependencias

El proyecto se organizará como un paquete Python utilizando `pyproject.toml`.

Se utilizará uv para:

- Gestión de dependencias.
- Resolución de versiones.
- Entornos virtuales.
- Ejecución de herramientas.
- Reproducibilidad de instalaciones.

Se mantendrá un fichero de bloqueo de dependencias.

## 13.3. Contenedorización

Se desarrollará un Dockerfile para construir la imagen del servicio.

Se utilizará Docker Compose para levantar el entorno local, incluyendo:

- Inventory Service.
- PostgreSQL.
- RabbitMQ.
- Keycloak.
- Prometheus.
- Grafana.
- Componentes de observabilidad adicionales.

Los componentes se incorporarán progresivamente.

---

# 14. Despliegue y CI/CD

## 14.1. Integración continua

Se utilizará GitHub Actions.

El pipeline comprobará:

1. Instalación de dependencias.
2. Formato y análisis estático.
3. Comprobación de tipos.
4. Unit tests.
5. Integration tests.
6. Construcción de la imagen Docker.

## 14.2. Entrega continua

Se preparará la publicación de imágenes Docker en un registro de contenedores.

Se contemplará un proceso de despliegue automatizado en un entorno cloud.

## 14.3. Requisitos de despliegue

- Configuración externa al contenedor.
- Gestión segura de secretos.
- Migraciones controladas.
- Logs accesibles.
- Health checks.
- Apagado ordenado.
- Soporte para múltiples instancias.
- Separación entre entornos.

No se establecerá inicialmente un proveedor cloud obligatorio. La solución deberá ser desplegable en plataformas de contenedores habituales.

---

# 15. Requisitos no funcionales

## RNF-01. Mantenibilidad

La aplicación deberá estar organizada por responsabilidades, con dependencias explícitas y bajo acoplamiento entre capas.

## RNF-02. Testabilidad

La lógica de negocio deberá poder probarse sin necesidad de ejecutar servicios externos.

## RNF-03. Consistencia

Las operaciones críticas sobre inventario y reservas deberán garantizar las invariantes del dominio incluso bajo concurrencia.

## RNF-04. Escalabilidad

El servicio deberá permitir ejecutar varias instancias simultáneamente.

No se dependerá de estado almacenado exclusivamente en memoria del proceso.

## RNF-05. Resiliencia

Los fallos temporales de servicios externos deberán tratarse mediante mecanismos adecuados de timeout, reintento e idempotencia.

## RNF-06. Seguridad

El acceso a operaciones protegidas deberá estar autenticado y autorizado.

## RNF-07. Observabilidad

Las operaciones deberán poder diagnosticarse mediante logs, métricas y trazas.

## RNF-08. Rendimiento

Se evitarán consultas innecesarias, operaciones bloqueantes en el event loop y transacciones excesivamente largas.

## RNF-09. Portabilidad

La aplicación deberá poder ejecutarse en diferentes entornos mediante contenedores.

## RNF-10. Evolución

Los contratos de API y eventos deberán permitir incorporar nuevas funcionalidades sin romper innecesariamente a los consumidores existentes.

---

# 16. Plan de desarrollo incremental

El proyecto se desarrollará mediante las siguientes fases.

| Fase | Objetivo | Entregable principal |
|---|---|---|
| 0 | Preparación del entorno Python | Proyecto ejecutable |
| 1 | API REST básica | CRUD inicial y validación |
| 2 | Arquitectura de aplicación | Capas y casos de uso |
| 3 | Persistencia | PostgreSQL, SQLAlchemy y Alembic |
| 4 | Testing | Suite automatizada |
| 5 | Seguridad | JWT, Keycloak y permisos |
| 6 | Mensajería | RabbitMQ y Outbox |
| 7 | Observabilidad | Logs, métricas y trazas |
| 8 | Empaquetado y despliegue | Docker y CI/CD |

## Fase 0. Preparación

- Instalar y configurar Python.
- Configurar uv.
- Crear el proyecto.
- Configurar pyproject.toml.
- Configurar Git.
- Preparar el entorno de desarrollo.
- Crear una primera aplicación FastAPI.

## Fase 1. API REST básica

- Implementar endpoints.
- Crear esquemas Pydantic.
- Validar peticiones.
- Gestionar errores.
- Implementar almacenamiento temporal en memoria.

El objetivo es aprender FastAPI sin introducir todavía una base de datos.

## Fase 2. Arquitectura

- Separar API y lógica de aplicación.
- Introducir entidades de dominio.
- Implementar casos de uso.
- Definir interfaces.
- Introducir inyección de dependencias.
- Implementar Repository y Unit of Work cuando sean necesarios.

## Fase 3. Persistencia

- Integrar PostgreSQL.
- Introducir SQLAlchemy.
- Implementar repositorios.
- Gestionar sesiones.
- Incorporar transacciones.
- Crear migraciones.
- Resolver problemas de concurrencia.

## Fase 4. Testing

- Introducir Pytest.
- Crear pruebas unitarias.
- Crear pruebas de integración.
- Probar endpoints.
- Gestionar fixtures.
- Aislar dependencias.

## Fase 5. Seguridad

- Configurar Keycloak.
- Crear clientes.
- Obtener y validar JWT.
- Implementar autorización.
- Proteger endpoints.

## Fase 6. Mensajería

- Incorporar RabbitMQ.
- Publicar eventos.
- Implementar Outbox.
- Crear consumidores.
- Introducir reintentos.
- Implementar idempotencia.
- Añadir expiración automática de reservas.

## Fase 7. Observabilidad

- Logging estructurado.
- Métricas.
- Trazas distribuidas.
- Health checks.
- Dashboards.
- Alertas.

## Fase 8. Despliegue

- Construir Dockerfile.
- Preparar Docker Compose.
- Crear pipeline de GitHub Actions.
- Publicar imágenes.
- Preparar despliegue cloud.

---

# 17. Criterios de aceptación globales

Se considerará completado el proyecto cuando:

1. Sea posible gestionar inventario mediante una API REST documentada.
2. Las reglas de negocio se cumplan incluso ante peticiones concurrentes.
3. Las operaciones de reserva y confirmación sean transaccionales.
4. La persistencia se realice mediante PostgreSQL.
5. Exista una estrategia automatizada de testing.
6. La API esté protegida mediante autenticación y autorización.
7. Los eventos se publiquen mediante RabbitMQ con garantías de consistencia entre base de datos y Outbox.
8. Los consumidores soporten reintentos y mensajes duplicados.
9. Exista instrumentación de logs, métricas y trazas.
10. El servicio pueda ejecutarse en contenedores.
11. Exista un pipeline de integración continua.
12. La aplicación pueda desplegarse en un entorno productivo.

---

# 18. Decisiones y cuestiones pendientes

Las siguientes decisiones se podrán concretar durante el desarrollo, documentándolas mediante Architecture Decision Records (ADR):

- Elección entre SQLAlchemy síncrono y asíncrono.
- Estrategia de concurrencia en PostgreSQL.
- Estructura definitiva de paquetes.
- Modelo de excepciones de dominio.
- Implementación de CQRS.
- Librería o implementación propia para mensajería.
- Estrategia de publicación y reintentos del Outbox.
- Estrategia de expiración de reservas.
- Modelo definitivo de roles y permisos.
- Proveedor cloud y plataforma de despliegue.
- Política de versionado de eventos.

Estas decisiones no deberán bloquear las primeras fases.

---

# 19. Consideraciones para el aprendizaje

Este proyecto no pretende reproducir artificialmente una arquitectura empresarial desde el primer día.

Se aplicarán los siguientes principios:

1. **Aprendizaje incremental:** cada fase partirá de una aplicación funcional.
2. **Complejidad justificada:** no se introducirán patrones o tecnologías sin una necesidad concreta.
3. **Comparación de ecosistemas:** cuando sea útil, se compararán las soluciones Python con sus equivalentes en .NET.
4. **Decisiones documentadas:** las decisiones arquitectónicas relevantes se registrarán mediante ADR.
5. **Calidad profesional:** se prestará atención a testing, mantenibilidad, seguridad, rendimiento y operabilidad.
6. **Autonomía:** el objetivo es comprender los mecanismos internos y poder tomar decisiones, no limitarse a reproducir tutoriales.

El resultado final será un servicio de inventario desarrollado con Python y FastAPI, integrado en un ecosistema distribuido y con una arquitectura preparada para evolucionar.

**Fin de la especificación.**