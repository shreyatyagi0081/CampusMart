# CampusMart

CampusMart is a full-stack student marketplace for buying and selling books, electronics, laptops, stationery, hostel essentials, sports equipment, and other campus products.

## Stack and features

- React 18, Vite, Bootstrap 5, React Router, Axios, React Icons
- Python 3.11+, Django 4.2, Django REST Framework, SimpleJWT
- PostgreSQL by default; SQLite is an explicit local fallback
- drf-spectacular Swagger documentation
- JWT accounts and profiles, products and categories, cart and checkout, buyer/seller orders, participant-only conversations, completed-order reviews, dashboards, and Django administration

## Local development

### Backend

Install PostgreSQL and create a database and role for local development. From PowerShell:

```powershell
cd backend
py -3.11 -m venv ..\.venv311
..\.venv311\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend/.env` with the local PostgreSQL database name, user, password, host, and port. The template's database values are examples, not credentials. The template sets `DEBUG=True` for local work; production must explicitly set it to `False`.

```powershell
..\.venv311\Scripts\python.exe manage.py check
..\.venv311\Scripts\python.exe manage.py migrate
..\.venv311\Scripts\python.exe manage.py seed_demo_products
..\.venv311\Scripts\python.exe manage.py createsuperuser
..\.venv311\Scripts\python.exe manage.py runserver
```

The API is at `http://localhost:8000/api/`; Swagger is at `http://localhost:8000/api/docs/`.

The demo seed command is development-only: it requires `DEBUG=True`, a local PostgreSQL host, and refuses production-named databases. It adds 20 sample listings and four seller accounts without changing existing products or accounts. Newly generated seller passwords are written to the ignored, local-only `backend/DEMO_ACCOUNTS.local.md`; do not commit or share that file. Images are bundled under `backend/seed_assets/products/` and copied into local media storage when seeding.

### Frontend

From a second PowerShell window:

```powershell
cd frontend
npm ci
Copy-Item .env.example .env
npm run dev
```

Open `http://localhost:5173`. The development API URL is configured in `frontend/.env`.

## Database configuration

PostgreSQL is the default backend. Configure either:

- `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT`; or
- `DATABASE_URL` using the connection string supplied by the PostgreSQL host. `DATABASE_URL` takes precedence when set.

The backend requires an actual PostgreSQL configuration and does not silently fall back to SQLite. To opt into SQLite for local development only, set `DB_ENGINE=django.db.backends.sqlite3` and `DB_NAME=db.sqlite3`. This does not migrate or replace data in any other database.

## Environment variables

### Backend

Set these in the hosting provider's secret/environment settings, not in source control:

| Variable | Production value |
| --- | --- |
| `DEBUG` | `False` |
| `DJANGO_SECRET_KEY` | Unique generated secret, at least 50 characters. `SECRET_KEY` is also accepted as an alias. |
| `ALLOWED_HOSTS` | Comma-separated backend hostnames, without schemes, e.g. `api.example.com` |
| `CORS_ALLOWED_ORIGINS` | Comma-separated HTTPS frontend origins, e.g. `https://campus.example.com` |
| `CSRF_TRUSTED_ORIGINS` | HTTPS origins that need Django CSRF trust; include the frontend origin if using cross-origin cookie/session requests. |
| `DATABASE_URL` | Optional PostgreSQL connection URL. If omitted, use the five `DB_*` values below. |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | PostgreSQL database connection values; `DB_PASSWORD` must remain secret. |
| `MEDIA_ROOT` | Optional path for filesystem uploads. Use only a persistent mount if choosing disk-based storage. |
| `SECURE_HSTS_INCLUDE_SUBDOMAINS`, `SECURE_HSTS_PRELOAD` | Optional booleans. Leave false unless every affected hostname is HTTPS-only and preload eligibility is understood. |

Production settings reject missing/short secret keys, non-PostgreSQL databases, wildcard/empty hosts, and missing or non-HTTPS CORS origins. HTTPS redirects, secure session/CSRF cookies, and one-year HSTS are enabled when `DEBUG=False`. The reverse proxy must set `X-Forwarded-Proto` correctly for HTTPS detection.

### Frontend

Set `VITE_API_URL` to the complete deployed API base URL, including `/api`, in the frontend provider **before the production build**. Vite embeds this value into the generated JavaScript; it is configuration, not a secret. The frontend `.env.example` contains a localhost value for local development only. Production builds do not use that localhost fallback.

## Deployment requirements

The existing setup targets a Render Python web service for Django and a Vercel project rooted at `frontend` for the Vite app. Equivalent providers can be used if they supply the same PostgreSQL, HTTPS, environment-variable, static-file, and media-storage capabilities.

### Django backend

1. Configure a production PostgreSQL database and set the backend variables above in the provider dashboard.
2. Set the backend root to `backend`, install `requirements.txt`, and run `collectstatic` and migrations as deployment/release steps.
3. Start the service with `gunicorn config.wsgi:application`.
4. Configure the provider's HTTPS proxy to forward `X-Forwarded-Proto`; verify Django redirects HTTP to HTTPS.
5. WhiteNoise serves collected Django static assets, including admin assets. `STATIC_ROOT` is `backend/staticfiles`.
6. Configure persistent media storage before accepting production image uploads (see below).

Useful deployment commands:

```powershell
..\.venv311\Scripts\python.exe manage.py check
..\.venv311\Scripts\python.exe manage.py check --deploy
..\.venv311\Scripts\python.exe manage.py migrate --noinput
..\.venv311\Scripts\python.exe manage.py collectstatic --noinput
```

Run migrations against the intended production database, not a local database.

### React frontend

Set the project root to `frontend`, install with `npm ci`, configure `VITE_API_URL` to the deployed Django API, then run `npm run build`. Configure the frontend's HTTPS origin in the backend's `CORS_ALLOWED_ORIGINS`. The production `dist` output is a static site; the API URL must be set at build time.

## Persistent image storage

Local development continues to use Django's filesystem storage under `backend/media` (or the configured `MEDIA_ROOT`). The Django development server serves local media only while `DEBUG=True`; production must not rely on that route or an ephemeral service filesystem.

**Recommended for production:** use an S3-compatible object store such as Cloudflare R2 for product and avatar images. Objects can be served from a custom HTTPS media domain and remain available across backend deploys/instances. The project does not yet include an object-storage adapter; integrating R2 requires adding and configuring `django-storages`/its S3 client, bucket access policy, public/custom-domain URLs, and upload tests. Keep local `FileSystemStorage` as the development backend.

Cloudflare's published Standard R2 pricing currently includes 10 GB-month storage, 1 million Class A requests, and 10 million Class B requests monthly; above the included allowance, listed rates are $0.015/GB-month, $4.50/million Class A, and $0.36/million Class B, with no egress charge. Rates and free allowances can change; confirm the [current R2 pricing](https://developers.cloudflare.com/r2/pricing/) before adopting it.

If staying entirely on Render for a single backend instance, a Render Persistent Disk can preserve local media when `MEDIA_ROOT` points under its mount path. Render documents disks as available on paid services and currently lists SSD storage at $0.25/GB-month; media still needs an HTTPS serving path, and a single service disk is not shared object storage for horizontally scaled instances. See [Render disk documentation](https://render.com/docs/disks) and [current Render pricing](https://render.com/pricing). Do not use the ephemeral filesystem for uploads.

## Verification before deployment

Backend, from `backend`:

```powershell
..\.venv311\Scripts\python.exe manage.py check
..\.venv311\Scripts\python.exe manage.py check --deploy
..\.venv311\Scripts\python.exe manage.py spectacular --validate --file NUL
..\.venv311\Scripts\python.exe manage.py makemigrations --check --dry-run
..\.venv311\Scripts\python.exe manage.py migrate --check
..\.venv311\Scripts\python.exe manage.py test
```

Frontend, from `frontend`:

```powershell
npm ci
npm run build
npm run lint
```

Before release, verify the production API health and Swagger endpoints over HTTPS, admin/static assets, CORS preflight from the real frontend origin, login/token refresh, database connectivity, and image upload plus public image retrieval after a backend restart/redeploy.

## Local demo catalog

The image files and source/license attributions are listed in [backend/seed_assets/README.md](./backend/seed_assets/README.md). Seeded image files are stored in `backend/media/products/demo/`; the app serves them through its normal media URLs, with category-specific image fallbacks if a file is unavailable.

## Deployment status

No hosting provider, production domain, production credentials, or persistent media bucket is configured by this repository. Do not deploy until these provider settings and image storage have been configured and the production verification steps pass.
