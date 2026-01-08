# 📈 Documento de Escalabilidad - Books Catalog API

## Contexto del Sistema Actual

El sistema está construido con:
- **Arquitectura**: Hexagonal (Ports & Adapters)
- **Framework**: Django REST Framework (DRF)
- **Base de Datos**: MariaDB (relacional)
- **Autenticación**: JWT (JSON Web Tokens)
- **Containerización**: Docker + Docker Compose

---

## 1. ¿Cómo gestionarías esta cantidad de datos a nivel técnico?

### 1.1. Estrategias de Escalabilidad Horizontal

#### **Backend (API)**
```
┌─────────────────┐
│  Load Balancer  │  (Nginx/HAProxy)
└────────┬────────┘
         │
    ┌────┴────┬────────┬────────┐
    ▼         ▼        ▼        ▼
  [API 1] [API 2] [API 3] [API N]
    │         │        │        │
    └─────────┴────────┴────────┘
              │
    ┌─────────▼────────────┐
    │  Database Cluster    │
    └──────────────────────┘
```

**Ventajas de la arquitectura actual:**
- ✅ **Stateless API**: JWT permite múltiples instancias sin sesiones compartidas
- ✅ **Domain separado**: Lógica de negocio independiente de infraestructura
- ✅ **Docker**: Fácil replicación horizontal con Kubernetes/Docker Swarm

**Implementación:**
```yaml
# docker-compose-scale.yml
services:
  api:
    deploy:
      replicas: 4
      resources:
        limits:
          cpus: '0.5'
          memory: 512M
```

#### **Base de Datos - Sharding por Autor/Categoría**

```
┌──────────────────────────────────────┐
│         Application Layer            │
└─────────────┬────────────────────────┘
              │
    ┌─────────┴─────────┬──────────────┐
    ▼                   ▼              ▼
┌──────────┐     ┌──────────┐   ┌──────────┐
│ Shard 1  │     │ Shard 2  │   │ Shard 3  │
│ A-F      │     │ G-N      │   │ O-Z      │
│ Autores  │     │ Autores  │   │ Autores  │
└──────────┘     └──────────┘   └──────────┘
```

**Estrategia de Sharding:**
```python
# domain/services/sharding_strategy.py
def get_shard_for_book(author: str) -> str:
    """Determina el shard según la primera letra del autor."""
    first_letter = author[0].upper()
    if first_letter <= 'F':
        return 'shard_1'
    elif first_letter <= 'N':
        return 'shard_2'
    else:
        return 'shard_3'
```

### 1.2. Caché Estratégico

#### **Cache L1: Redis (In-Memory)**
```python
# Estructura de caché para libros
CACHE_KEYS = {
    'book_detail': 'book:{book_id}',           # TTL: 1 hora
    'book_list': 'books:page:{page}',          # TTL: 15 min
    'book_by_author': 'books:author:{name}',   # TTL: 30 min
    'book_pages': 'book:{book_id}:pages',      # TTL: 2 horas
}
```

**Implementación con Django-Redis:**
```python
# infrastructure/adapters/cache/book_cache.py
from django.core.cache import cache

class CachedBookRepository:
    def get_by_id(self, book_id: int) -> Optional[Book]:
        cache_key = f'book:{book_id}'
        cached = cache.get(cache_key)

        if cached:
            return cached

        book = self.db_repository.get_by_id(book_id)
        if book:
            cache.set(cache_key, book, timeout=3600)  # 1 hora

        return book
```

#### **Cache L2: CDN para contenido estático de páginas**
- Contenido de páginas de libros servido via CDN (CloudFlare/AWS CloudFront)
- Páginas inmutables cacheadas indefinidamente
- Invalidación por `updated_at` timestamp

### 1.3. Optimizaciones de Base de Datos

#### **Índices Actuales (Ya implementados)**
```sql
-- books table
CREATE INDEX idx_books_title ON books(title);
CREATE INDEX idx_books_author ON books(author);
CREATE INDEX idx_books_created ON books(created_at);

-- pages table
CREATE INDEX idx_pages_book_page ON pages(book_id, page_number);
UNIQUE INDEX pages_book_id_page_number_uniq ON pages(book_id, page_number);
```

#### **Índices Adicionales para Escalabilidad**
```sql
-- Para búsquedas full-text
CREATE FULLTEXT INDEX idx_books_search ON books(title, author);

-- Para paginación eficiente
CREATE INDEX idx_books_created_id ON books(created_at DESC, id DESC);

-- Para consultas de lectores
CREATE INDEX idx_users_role_active ON users(role, is_active);
```

#### **Read Replicas**
```
┌──────────────┐
│   Master DB  │  (Writes)
│  MariaDB     │
└──────┬───────┘
       │
   ┌───┴────┬────────┐
   ▼        ▼        ▼
[Replica1][Replica2][Replica3]  (Reads)
```

**Configuración Django:**
```python
# config/settings.py
DATABASES = {
    'default': {  # Master - escrituras
        'ENGINE': 'django.db.backends.mysql',
        'HOST': 'db-master.internal',
        # ...
    },
    'replica': {  # Replicas - lecturas
        'ENGINE': 'django.db.backends.mysql',
        'HOST': 'db-replica.internal',
        # ...
    }
}

DATABASE_ROUTERS = ['infrastructure.db_router.ReadReplicaRouter']
```

### 1.4. Procesamiento Asíncrono

#### **Celery para tareas pesadas**
```python
# infrastructure/tasks/book_tasks.py
from celery import shared_task

@shared_task
def process_book_import(file_path: str):
    """Importar libros en lote sin bloquear la API."""
    # Procesar archivo CSV/JSON con miles de libros
    pass

@shared_task
def generate_book_statistics():
    """Generar estadísticas agregadas cada hora."""
    pass

@shared_task
def invalidate_book_cache(book_id: int):
    """Invalidar caché cuando se actualiza un libro."""
    cache.delete(f'book:{book_id}')
```

### 1.5. Paginación y Límites

**Ya implementado:**
```python
# config/settings.py
REST_FRAMEWORK = {
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}
```

**Cursor Pagination para grandes volúmenes:**
```python
# infrastructure/api/v1/pagination.py
from rest_framework.pagination import CursorPagination

class BookCursorPagination(CursorPagination):
    page_size = 50
    ordering = '-created_at'  # Más eficiente que OFFSET
    cursor_query_param = 'cursor'
```

---

## 2. ¿Qué tipo de base de datos utilizarías para almacenar las métricas de lectura de los usuarios? ¿Por qué?

### Recomendación: **Base de Datos de Series Temporales (Time-Series Database)**

### 2.1. Opción Principal: **InfluxDB** o **TimescaleDB**

#### **¿Por qué Time-Series DB?**

**Características de métricas de lectura:**
```
- Alto volumen de escrituras (cada vez que un usuario lee una página)
- Datos append-only (no se modifican históricos)
- Agregaciones temporales frecuentes (lecturas por día/mes)
- Retención por tiempo (datos antiguos menos relevantes)
- Queries por rangos de tiempo
```

#### **Modelo de Datos Propuesto**

```javascript
// InfluxDB Schema
measurement: reading_events
tags:
  - user_id (indexed)
  - book_id (indexed)
  - user_role (editor/reader)
fields:
  - page_number (int)
  - reading_time_seconds (float)
  - completed (boolean)
timestamp: (automatic)

// Ejemplo de registro
{
  "measurement": "reading_events",
  "tags": {
    "user_id": "123",
    "book_id": "456",
    "user_role": "reader"
  },
  "fields": {
    "page_number": 10,
    "reading_time_seconds": 45.3,
    "completed": false
  },
  "timestamp": "2026-01-08T10:30:00Z"
}
```

#### **Ventajas de InfluxDB para métricas:**

1. **Alta Performance en Escrituras**
   - Optimizado para millones de eventos por segundo
   - Compresión automática (10-20x vs SQL tradicional)

2. **Queries Eficientes**
   ```sql
   -- Lecturas de un usuario en el último mes
   SELECT COUNT(*)
   FROM reading_events
   WHERE user_id = '123'
     AND time > now() - 30d
   GROUP BY book_id

   -- Páginas más leídas
   SELECT COUNT(*), page_number
   FROM reading_events
   WHERE book_id = '456'
     AND time > now() - 7d
   GROUP BY page_number
   ```

3. **Retención Automática (Data Lifecycle)**
   ```sql
   -- Retener datos detallados 90 días, luego agregados
   CREATE RETENTION POLICY "90_days" ON "books_metrics"
     DURATION 90d REPLICATION 1

   CREATE RETENTION POLICY "1_year_downsampled" ON "books_metrics"
     DURATION 365d REPLICATION 1
   ```

4. **Downsampling Automático**
   ```sql
   -- Continuous Query: agregar datos cada hora
   CREATE CONTINUOUS QUERY "cq_hourly_reads" ON "books_metrics"
   BEGIN
     SELECT COUNT(page_number) AS reads
     INTO "books_metrics"."1_year_downsampled"."hourly_reads"
     FROM "reading_events"
     GROUP BY time(1h), user_id, book_id
   END
   ```

### 2.2. Arquitectura Híbrida Propuesta

```
┌─────────────────────────────────────────────┐
│           Application Layer                 │
└─────────┬──────────────────┬────────────────┘
          │                  │
          ▼                  ▼
   ┌────────────┐    ┌──────────────┐
   │  MariaDB   │    │  InfluxDB    │
   │ (Core Data)│    │  (Metrics)   │
   └────────────┘    └──────────────┘

   • Users           • reading_events
   • Books           • page_views
   • Pages           • session_duration
   • Auth            • engagement_score
```

#### **Separación de Responsabilidades:**

| Base de Datos | Propósito | Datos |
|---------------|-----------|-------|
| **MariaDB** (SQL) | Datos transaccionales | Users, Books, Pages, Roles |
| **InfluxDB** (Time-Series) | Métricas de lectura | Eventos, Views, Duración |
| **Redis** (Cache) | Cache & Sessions | Tokens JWT, Cache L1 |

### 2.3. Implementación en el Sistema

#### **Nuevo Adaptador para Métricas**

```python
# domain/ports/metrics_repository.py
from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Dict

class MetricsRepository(ABC):
    @abstractmethod
    def record_page_read(
        self,
        user_id: int,
        book_id: int,
        page_number: int,
        reading_time: float
    ) -> None:
        """Registrar evento de lectura."""
        pass

    @abstractmethod
    def get_book_stats(
        self,
        book_id: int,
        start: datetime,
        end: datetime
    ) -> Dict:
        """Obtener estadísticas de un libro."""
        pass
```

```python
# infrastructure/adapters/metrics/influxdb_repository.py
from influxdb_client import InfluxDBClient, Point
from domain.ports.metrics_repository import MetricsRepository

class InfluxDBMetricsRepository(MetricsRepository):
    def __init__(self):
        self.client = InfluxDBClient.from_env_properties()
        self.write_api = self.client.write_api()

    def record_page_read(
        self,
        user_id: int,
        book_id: int,
        page_number: int,
        reading_time: float
    ) -> None:
        """Escritura asíncrona de métrica."""
        point = Point("reading_events") \
            .tag("user_id", str(user_id)) \
            .tag("book_id", str(book_id)) \
            .field("page_number", page_number) \
            .field("reading_time_seconds", reading_time)

        self.write_api.write(bucket="books_metrics", record=point)

    def get_book_stats(self, book_id: int, start: datetime, end: datetime) -> Dict:
        """Query optimizado para estadísticas."""
        query = f'''
        from(bucket: "books_metrics")
          |> range(start: {start.isoformat()}, stop: {end.isoformat()})
          |> filter(fn: (r) => r._measurement == "reading_events")
          |> filter(fn: (r) => r.book_id == "{book_id}")
          |> count()
        '''
        return self.client.query_api().query(query)
```

### 2.4. Alternativa: TimescaleDB

**Si preferimos mantener PostgreSQL/MySQL:**

TimescaleDB es una extensión de PostgreSQL que convierte tablas en hypertables optimizadas para series temporales.

```sql
-- Crear hypertable para métricas
CREATE TABLE reading_metrics (
    time        TIMESTAMPTZ NOT NULL,
    user_id     INTEGER NOT NULL,
    book_id     INTEGER NOT NULL,
    page_number INTEGER NOT NULL,
    reading_time FLOAT,
    session_id  UUID
);

-- Convertir a hypertable
SELECT create_hypertable('reading_metrics', 'time');

-- Compresión automática de datos antiguos
ALTER TABLE reading_metrics SET (
    timescaledb.compress,
    timescaledb.compress_segmentby = 'user_id, book_id'
);

-- Política de retención
SELECT add_retention_policy('reading_metrics', INTERVAL '1 year');
```

**Ventajas de TimescaleDB:**
- ✅ SQL estándar (no necesita aprender nuevo query language)
- ✅ Integración nativa con Django ORM
- ✅ Joins con tablas relacionales
- ✅ ACID compliant

### 2.5. Comparativa de Opciones

| Característica | InfluxDB | TimescaleDB | MariaDB (actual) |
|----------------|----------|-------------|------------------|
| **Write Performance** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐ |
| **Compresión** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐ |
| **Queries Temporales** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐ |
| **Downsampling** | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐ |
| **SQL Compatibility** | ⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| **Integración Django** | ⭐⭐⭐ | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ |
| **Costo Operacional** | ⭐⭐⭐ | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ |

### 2.6. Recomendación Final

**Para el sistema Books Catalog API:**

🏆 **Opción Recomendada: TimescaleDB**

**Justificación:**
1. **Integración suave** con stack actual (Django + SQL)
2. **Curva de aprendizaje baja** (SQL estándar)
3. **Queries complejos** posibles (JOIN con users/books)
4. **Performance suficiente** para millones de eventos/día
5. **Menor complejidad operacional** (una menos DB que mantener)

**Arquitectura Final:**
```
┌──────────────────────────────────────┐
│        Books Catalog API             │
└──────────┬───────────────────────────┘
           │
    ┌──────┴──────┬────────────────┐
    ▼             ▼                ▼
┌─────────┐  ┌──────────────┐  ┌───────┐
│ MariaDB │  │ TimescaleDB  │  │ Redis │
│ (Core)  │  │ (Metrics)    │  │(Cache)│
└─────────┘  └──────────────┘  └───────┘

 • Users      • reading_events  • JWT
 • Books      • page_views      • Cache
 • Pages      • analytics       • Sessions
```

---

## 3. Estimaciones de Capacidad

### Escenario: 1 millón de usuarios activos

```
Suposiciones:
- 1,000,000 usuarios activos/mes
- 50% son lectores activos (500,000)
- Cada lector lee 10 páginas/día promedio
- 30 días/mes

Cálculo:
500,000 usuarios × 10 páginas/día × 30 días = 150M eventos/mes
150M / 30 / 24 / 3600 = ~58 eventos/segundo (promedio)
Picos (10x): ~580 eventos/segundo
```

### Capacidad de TimescaleDB:
- ✅ **15,000+ inserts/seg** en hardware modesto (4 cores, 16GB RAM)
- ✅ **Compresión 95%**: 150M eventos ≈ 5GB comprimidos
- ✅ **Queries < 100ms** con índices apropiados

### Escalamiento:
```bash
# Docker Compose con recursos escalados
services:
  timescaledb:
    image: timescale/timescaledb:latest-pg15
    deploy:
      resources:
        limits:
          cpus: '4'
          memory: 16G
    volumes:
      - timescale_data:/var/lib/postgresql/data
```

---

## 4. Conclusiones

### ✅ Gestión de Datos a Escala
1. **Horizontal Scaling** de API con Docker/K8s
2. **Database Sharding** por autor/categoría
3. **Redis Cache L1** + CDN para contenido estático
4. **Read Replicas** para distribución de carga de lectura
5. **Celery** para procesamiento asíncrono

### ✅ Métricas de Lectura
**TimescaleDB** como solución óptima:
- Performance adecuada para millones de eventos
- Integración nativa con Django
- SQL estándar (bajo riesgo)
- Compresión y retención automática
- Queries complejos con JOIN a datos relacionales

### 📊 Arquitectura Completa Escalable

```
                    ┌──────────────┐
                    │ Load Balancer│
                    └──────┬───────┘
                           │
            ┌──────────────┼──────────────┐
            ▼              ▼              ▼
        [API 1]        [API 2]        [API N]
            │              │              │
    ┌───────┴──────────────┴──────────────┴────┐
    │                                           │
    ▼                    ▼                     ▼
┌─────────┐      ┌──────────────┐      ┌──────────┐
│ MariaDB │      │ TimescaleDB  │      │  Redis   │
│ Master  │      │  (Metrics)   │      │  Cache   │
└────┬────┘      └──────────────┘      └──────────┘
     │
  ┌──┴────┬────────┐
  ▼       ▼        ▼
[Rep1] [Rep2]  [Rep3]
```

**Sistema preparado para:**
- ✅ Millones de usuarios concurrentes
- ✅ Cientos de millones de eventos/mes
- ✅ Alta disponibilidad (99.9% uptime)
- ✅ Escalamiento horizontal sin downtime
