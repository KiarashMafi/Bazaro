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
python manage.py migrate
python manage.py runserver
```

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
| `GET` | `/api/v1/adminpanel/summary/` | Accurate listing/account/category totals for the dashboard |

## Authentication and sessions

JWTs are issued by `POST /api/v1/user/auth/login` and refreshed by
`POST /api/v1/user/auth/refresh`. Access tokens are valid for **30 minutes** and refresh
tokens for **1 day**. Refresh tokens rotate on every refresh: the previous refresh token is
blacklisted and cannot be replayed.

- `POST /api/v1/user/auth/logout` (authenticated, body `{"refresh": "<token>"}`) blacklists
  the refresh token and the access token used for the request, so both are rejected
  immediately. Both front ends call this endpoint on sign-out.
- Changing the password via `PATCH /api/v1/user/manage/{id}/` invalidates all outstanding
  access and refresh tokens for that user; sign in again with the new password.

## Pagination

List endpoints that can grow over time return DRF page-number pagination objects
(`count`, `next`, `previous`, `results`) instead of plain arrays:

- `GET /api/v1/posts/feed/`
- `GET /api/v1/posts/manage/`
- `GET /api/v1/adminpanel/manage/posts/` (also supports `?is_approved=true|false`)
- `GET /api/v1/adminpanel/manage/users/` (also supports `?is_active=true|false`)
- `GET /api/v1/user/manage/`

The default page size is **10**. Clients can choose a page with `?page=2` and a page size with
`?page_size=25`, capped at **100** per page (`Bazaro.pagination.BazaroPagination`). Follow the
absolute `next` URL to load subsequent pages. The small category catalog
(`/api/v1/posts/cats/`) and the dashboard summary (`/api/v1/adminpanel/summary/`) remain
unpaginated.

Both front ends load the first page and offer a "Load more" control rather than requesting every
row up front.
