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

## 🔐 Autenticación

La API utiliza **JWT (JSON Web Tokens)** para autenticación.

### Login
```bash
curl -X POST http://localhost:8000/api/v1/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"email": "user@example.com", "password": "yourpassword"}'
```

Respuesta:
```json
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGc...",
  "user": {
    "id": 1,
    "username": "john_doe",
    "email": "user@example.com",
    "role": "editor"
  }
}
```

### Usar el token
```bash
curl -X GET http://localhost:8000/api/v1/users/ \
  -H "Authorization: Bearer YOUR_ACCESS_TOKEN"
```

### Endpoints de autenticación
- `POST /api/v1/auth/login/` - Login con email y contraseña
- `POST /api/v1/auth/refresh/` - Renovar access token
- `POST /api/v1/auth/verify/` - Verificar validez del token

## 🛠️ Tecnologías

- Django 5.0
- Django REST Framework 3.14
- MariaDB 11.2
- Docker & Docker Compose
- pytest
- drf-spectacular (OpenAPI)
