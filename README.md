# Bazaro

Bazaro is a classifieds marketplace built with Django REST Framework and React. It has two
front ends that share one API:

- **Storefront** (`/`) — browse listings, search by category, and sign up as a seller.
- **Admin console** (`/admin.html`) — a separate staff-only app for moderation and account
  management.

## Stack

- **Backend:** Django, Django REST Framework, Simple JWT, SQLite
- **Frontend:** React + Vite (`frontend/`), one multi-page build for both apps

## Running locally

### 1. Backend

```powershell
# from the project root
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env   # then set DJANGO_DEBUG=True and a local secret key
python manage.py migrate
python manage.py runserver
```

Backend configuration is read from environment variables (`.env` is loaded
automatically; real environment variables take precedence). See `.env.example`
for all supported keys. `DJANGO_DEBUG` defaults to `False` and a `DJANGO_SECRET_KEY`
is required in production; the API refuses to start without one.

The API is served at `http://127.0.0.1:8000/api/v1/`.

### 2. Frontend

```powershell
cd frontend
npm install
npm run dev
```

Vite prints the dev URL (usually `http://localhost:5173`). Both apps are available from the
same server:

- Storefront: `http://localhost:5173/`
- Admin console: `http://localhost:5173/admin.html`

The Vite dev server proxies `/api` requests to `http://127.0.0.1:8000`, so both apps talk to
the Django API from the same origin during development.

### Production build

```powershell
cd frontend
npm run build
```

This writes `dist/index.html` (storefront), `dist/admin.html` (admin console), and hashed
assets to `frontend/dist/`.

## Admin console

Sign in with a Django **staff** or **superuser** account. Create one with:

```powershell
python manage.py createsuperuser
```

The console includes:

- **Overview** — listing, account, and category totals plus recent submissions.
- **Listings** — search/filter by status or category, inspect details, approve or move a
  listing back to pending, and delete listings.
- **Users** — search and filter by account status, activate or deactivate accounts, inspect a
  seller's listings, and (as a superuser) create or delete users.
- **Categories** — create, rename, and delete categories, with per-category listing counts.

### Account activation

Signups created through the storefront start **inactive** and cannot sign in until an admin
activates them from **Users → Inactive → Activate**. The same toggle can block an existing
account again. Use the status filter to find accounts that are awaiting activation.

### Admin API

All admin endpoints require a JWT access token for a staff/superuser account.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/v1/user/manage/{id}/` | Signed-in user's own profile |
| `GET/POST` | `/api/v1/adminpanel/manage/posts/` | List or create listings |
| `GET/PATCH/DELETE` | `/api/v1/adminpanel/manage/posts/{id}/` | Inspect, moderate, or delete a listing |
| `GET/POST` | `/api/v1/adminpanel/manage/users/` | List or create seller accounts (create: superuser) |
| `GET/PATCH/DELETE` | `/api/v1/adminpanel/manage/users/{id}/` | Inspect, activate/deactivate, or delete a user (delete: superuser) |
| `GET/POST` | `/api/v1/posts/cats/` | List or create categories |
| `GET/PATCH/DELETE` | `/api/v1/posts/cats/{id}/` | Rename or delete a category |

The dashboard totals and category breakdown are computed in the frontend from these lists.

## Deploying to production

1. Install dependencies with `pip install -r requirements.txt` (add
   `psycopg[binary]` when using PostgreSQL).
2. Create a `.env` (or set equivalent environment variables) based on
   `.env.example`:

   - `DJANGO_DEBUG=False` and a strong, unique `DJANGO_SECRET_KEY`
     (`python -c "import secrets; print(secrets.token_urlsafe(50))"`).
   - `DJANGO_ALLOWED_HOSTS` with your real domain(s).
   - `CORS_ALLOWED_ORIGINS` (and `DJANGO_CSRF_TRUSTED_ORIGINS` if the frontend
     submits cookie-authenticated requests) with the frontend origin(s).
   - `DATABASE_URL=postgresql://user:password@host:5432/bazaro` (or individual
     `DB_*` variables). SQLite is the default for local development and small
     single-process deployments only; it is not recommended in production
     because it cannot serve concurrent writers reliably.
   - `MEDIA_ROOT` pointing to a persistent, backed-up volume (or use an S3 /
     object-storage backend via `STORAGES` for uploaded listings).
3. Collect static assets (served by WhiteNoise when installed):

   ```bash
   python manage.py migrate --noinput
   python manage.py collectstatic --noinput
   ```

4. Run the frontend build (`cd frontend && npm run build`) and serve
   `frontend/dist/` through your web server, or deploy it to a separate static
   host and add its origin to `CORS_ALLOWED_ORIGINS`.
5. Start the ASGI/WSGI server behind HTTPS (gunicorn example):

   ```bash
   gunicorn Bazaro.wsgi:application --bind 127.0.0.1:8000 --workers 3
   ```

   With `DJANGO_DEBUG=False`, Django enables HTTPS redirects, secure cookies,
   HSTS, and `SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')`.
   Terminate TLS in nginx (or your load balancer) and forward
   `X-Forwarded-Proto: https`. If you serve directly over TLS without a proxy,
   set `SECURE_SSL_REDIRECT=False`.
6. Serve uploaded media from `MEDIA_ROOT` at `/media/` with nginx, for example:

   ```nginx
   location /static/ { alias /srv/bazaro/staticfiles/; }
   location /media/  { alias /srv/bazaro/media/; }
   location / {
       proxy_pass http://127.0.0.1:8000;
       proxy_set_header Host $host;
       proxy_set_header X-Forwarded-Proto $scheme;
   }
   ```

   Do not use `manage.py runserver` in production, and do not use Django's
   debug media view (`if settings.DEBUG:` in `Bazaro/urls.py`) in production.
