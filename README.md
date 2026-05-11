# Backend Salud RedNorte 🏥

![Django](https://img.shields.io/badge/Django-092E20?style=for-the-badge&logo=django&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-3ECF8E?style=for-the-badge&logo=supabase&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white)

Ecosistema de microservicios de alto rendimiento para la gestión de salud integral. Este sistema utiliza una arquitectura orientada a servicios coordinada por un **BFF (Backend for Frontend)** para optimizar la latencia y la seguridad en entornos web.

---

## 🏗️ Arquitectura del Sistema

El sistema se divide en servicios especializados que se comunican de forma asíncrona:

```mermaid
graph TD
    Client[Frontend Web / Mobile] --> BFF[BFF Web - Puerto 8000]
    BFF --> Auth[MS Auth - Puerto 8001]
    BFF --> Ficha[MS Ficha - Puerto 8002]
    BFF --> Citas[MS Citas - Puerto 8003]
    Auth --> DB[(Supabase sa-east-1)]
    Ficha --> DB
    Citas --> DB
```

### Componentes Principales:

*   **BFF Web (API Orchestrator):** Punto único de entrada. Agrega datos de múltiples servicios y gestiona la seguridad JWT mediante cookies `HttpOnly`.
*   **Microservicio de Autenticación:** Gestión de usuarios, perfiles y roles (Admin, Médico, Paciente).
*   **Microservicio de Citas:** Motor de agenda, gestión de disponibilidad y sistema de lista de espera con reasignación inteligente.
*   **Microservicio de Ficha Médica:** Historial clínico, gestión de enfermedades CIE-10, alergias y antecedentes.

---

## 🚀 Tecnologías y Optimizaciones

*   **Paralelismo:** Implementación de `asyncio.gather` en el BFF para reducir tiempos de respuesta hasta en un 60% en operaciones complejas.
*   **Latencia Mínima:** Infraestructura desplegada en la región **sa-east-1 (Brasil)** para servir a usuarios en Sudamérica con retardos inferiores a 50ms.
*   **Conexiones Persistentes:** Configuración de `CONN_MAX_AGE` para reutilizar túneles de conexión a la base de datos Supabase.
*   **Seguridad:** Implementación de autenticación JWT con tokens de acceso y refresco.

---

## 🛠️ Instalación y Despliegue

### Requisitos
*   Docker y Docker Compose
*   Cuenta en Supabase (o PostgreSQL local)

### Pasos para ejecutar localmente

1. **Clonar el proyecto:**
   ```bash
   git clone https://github.com/tu-usuario/Backend_Salud_RedNorte.git
   cd Backend_Salud_RedNorte
   ```

2. **Configurar el Entorno:**
   Cada directorio posee su propio archivo `.env`. Asegúrate de configurar las credenciales de base de datos en:
   - `./service_auth/.env`
   - `./service_citas/.env`
   - `./service_ficha/.env`
   - `./bff_web/.env`

3. **Levantar la Infraestructura:**
   ```bash
   docker compose up --build -d
   ```

4. **Ejecutar Migraciones:**
   ```bash
   # Microservicio Auth
   docker exec -it rednorte_auth python manage.py migrate
   # Microservicio Citas
   docker exec -it rednorte_citas python manage.py migrate
   # Microservicio Ficha
   docker exec -it rednorte_ficha python manage.py migrate
   ```

---

## 📄 Endpoints Estratégicos (BFF)

| Método | Endpoint | Descripción |
| :--- | :--- | :--- |
| `POST` | `/auth/login` | Inicio de sesión y generación de cookies de seguridad. |
| `POST` | `/auth/registro` | Registro atómico de paciente y creación automática de ficha. |
| `GET` | `/catalogos` | Carga masiva de sucursales, médicos y especialidades. |
| `GET` | `/citas/disponibilidad` | Consulta de bloques horarios disponibles por médico. |
| `PATCH` | `/citas/atender/{id}` | Orquestación de atención médica y actualización de historial. |

---

## 📁 Estructura del Repositorio

```text
.
├── bff_web/            # Gateway y agregador de servicios
├── service_auth/       # Gestión de identidad y seguridad
├── service_citas/      # Lógica de agenda y disponibilidad
├── service_ficha/      # Registros clínicos y médicos
└── docker-compose.yml  # Definición de contenedores y red
```

---

## ⚖️ Licencia

Este proyecto es propiedad de **Salud RedNorte**. Todos los derechos reservados.
