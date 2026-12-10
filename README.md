# MAISON storefront

The `website/` directory contains the storefront. The Django API in `backend/` uses PostgreSQL for product data and orders.

## Run locally

1. A local `.env` file holds the PostgreSQL password, Django secret key, and initial admin credentials. If it is missing, copy `.env.example` to `.env` and replace the placeholders with strong random values.
2. Run `docker compose up --build`.
3. Open [http://localhost:8080](http://localhost:8080). The CMS is at `/admin/`; sign in with `DJANGO_ADMIN_USERNAME` and `DJANGO_ADMIN_PASSWORD` from `.env`. The API health check is at `/api/health`.

The first backend start applies Django migrations, seeds the sample catalog and starter CMS content, and creates the configured admin user. The backend runs on Gunicorn rather than Django's development server; worker and thread counts can be tuned with `WEB_CONCURRENCY` and `GUNICORN_THREADS`. PostgreSQL data and uploaded CMS images are kept in the `maison-postgres-data` and `maison-media-data` Docker volumes; `docker compose down` stops the services without deleting that data.

## Current API

- `GET /api/products` and `GET /api/offers` read the seeded catalog from PostgreSQL.
- `GET /api/homepage-content` and `GET /api/pages/{slug}` provide the published CMS content used by the storefront.
- `POST /api/orders` creates a cash-on-delivery order, checks and reserves variant stock in a database transaction, and returns a tracking reference.
- `GET /api/orders/{reference}` returns order status and total without exposing customer details.

Use Django Admin to manage products, variant images and inventory, offers, order statuses, homepage banners/sections, and informational pages. Product and variant image uploads are persisted in the media volume. Admin user creation is idempotent and does not reset an existing password when the container restarts.

## CRM module

CRM is a separate Django admin app. It includes lead management, 360-degree customer records, sales pipeline deals, and follow-up activities under the `CRM` admin section. CRM users can be assigned to leads, deals, and activities. Sales and content management remain separate modules.

Order prices and stock are calculated by the server, not trusted from the browser. The current checkout supports cash on delivery only. Customer login, SSLCommerz checkout, and real fulfillment are not implemented. This Compose configuration runs Gunicorn but keeps `DEBUG=true`; do not use it to process live customer orders. Before production, set `DEBUG=false`, configure allowed hosts and HTTPS, and change the generated admin password, database password, and Django secret key.