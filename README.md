# Books Catalog API

API REST para gestión de catálogo de libros, construida con Django REST Framework siguiendo arquitectura hexagonal.

## 🎯 Tipos de Usuarios

- **Editores**: Crean y gestionan contenido (libros, autores, categorías)
- **Lectores**: Consumen contenido (visualizan libros, buscan, filtran)

## 🏗️ Arquitectura

El proyecto sigue **Arquitectura Hexagonal (Ports & Adapters)**:

- **Domain (Core)**: Lógica de negocio pura (Entities, Services, Ports)
- **Infrastructure**: Adaptadores (Django ORM, DRF ViewSets, API Endpoints)

## 📂 Estructura del Proyecto

```
.
├── src/
│   ├── manage.py
│   ├── config/                    # Django settings
│   ├── domain/                    # CORE (Business Logic)
│   │   ├── entities/              # Domain Models (Pydantic/Dataclasses)
│   │   ├── services/              # Use Cases
│   │   └── ports/                 # Interfaces (Repository, etc.)
│   └── infrastructure/            # ADAPTERS
│       ├── adapters/              # Port Implementations
│       │   └── repositories/      # Django ORM Repositories
│       ├── api/                   # DRF Endpoints
│       │   └── v1/
│       └── persistence/           # Django Models (ORM)
└── tests/
    ├── unit/                      # Domain logic tests
    └── integration/               # API and DB tests
```

## 🚀 Setup

### Iniciar el proyecto

```bash
docker-compose up --build -d
```

### Ejecutar tests

```bash
docker-compose exec api pytest
```

### Crear superusuario

```bash
docker-compose exec api python src/manage.py createsuperuser
```

## 📖 Documentación API

- **Swagger UI**: http://localhost:8000/api/schema/swagger-ui/
- **ReDoc**: http://localhost:8000/api/schema/redoc/
- **OpenAPI Schema**: http://localhost:8000/api/schema/

## 🛠️ Tecnologías

- Django 5.0
- Django REST Framework 3.14
- MariaDB 11.2
- Docker & Docker Compose
- pytest
- drf-spectacular (OpenAPI)
