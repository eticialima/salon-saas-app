# SalaoBeleza

MVP for a SaaS management system for salons, beauty studios, and barbershops.

The initial goal is to organize daily operations with scheduling, clients, services, manual WhatsApp communication, and basic finance.

## Stack

- Backend: Django + Django REST Framework
- Database: PostgreSQL via Docker
- Frontend: Angular + Angular Material + SCSS
- Local orchestration: Docker Compose

## MVP Modules

- Schedule by professional
- Client registration
- Professional registration
- Service registration
- Ready-to-use WhatsApp message templates
- Automatic finance entry when an appointment is completed
- Business isolation using authenticated membership
- SaaS plans, mock subscription, and internal support view

## Running Locally

Start all services:

```bash
docker compose up -d
```

Stop the services:

```bash
docker compose down
```

View logs:

```bash
docker compose logs -f
```

## Local URLs

- Frontend: http://localhost:4200
- Backend/API: http://localhost:8000/api
- Django Admin: http://localhost:8000/admin

## Demo Data

After starting the backend with Docker, create the main fake dataset with:

```bash
docker compose run --rm backend python manage.py seed_demo --reset-demo
```

This command creates `SalonABC` with:

- 1 demo business
- owner, reception, and professional logins
- plans and mock subscription
- clients, professionals, and services
- past and future appointments
- availability blocks
- WhatsApp mock templates and logs
- payments, expenses, and cash closings

Use this command without `--reset-demo` to complete/update the dataset without deleting `SalonABC`:

```bash
docker compose run --rm backend python manage.py seed_demo
```

Main demo credentials:

- Owner: `admin@salon.local` / `admin123`
- Reception: `reception@salon.local` / `admin123`
- Professional: `professional@salon.local` / `admin123`

To create a second fake dataset focused on manicure and pedicure:

```bash
docker compose run --rm backend python manage.py seed_manicure_demo --reset-demo
```

This command creates `SalonXYZ` with clients, professionals, services, appointments, availability blocks, finance data, and WhatsApp mock messages.

Manicure demo credentials:

- Owner: `nails@salon.local` / `admin123`
- Reception: `schedule.nails@salon.local` / `admin123`
- Professional: `manicure@salon.local` / `admin123`

## Main Structure

```text
backend/
  core/                 Django configuration
  apps/salon/           business/tenant, plans, availability
  apps/users/           users and team memberships
  apps/employees/       professionals
  apps/clients/         clients
  apps/services/        services
  apps/appointments/    schedule and timeline
  apps/payment/         finance
  apps/message_templates/ communication templates and logs

frontend/
  src/app/core/         API, store, and models
  src/app/features/     application screens
  src/app/shared/       shared helpers
```

## Current Status

Functional local development base with authentication, role-based access, mock subscription, business data isolation, public booking, communication mocks, and finance reports. It still does not include official WhatsApp, email, or real billing integrations.
