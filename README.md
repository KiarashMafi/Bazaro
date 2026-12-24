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
| `GET/PATCH/DELETE` | `/api/v1/user/manage/{id}/` | Signed-in user's own profile (changing the password revokes all sessions) |
| `POST` | `/api/v1/user/auth/login` | Obtain access + refresh tokens (access: 15 min, refresh: 1 day) |
| `POST` | `/api/v1/user/auth/refresh` | Rotate refresh token (previous refresh is blacklisted) |
| `POST` | `/api/v1/user/auth/logout` | Blacklist the submitted refresh token and revoke all tokens for the signed-in user (`{"refresh": "..."}`) |
| `GET/POST` | `/api/v1/adminpanel/manage/posts/` | List or create listings |
| `GET/PATCH/DELETE` | `/api/v1/adminpanel/manage/posts/{id}/` | Inspect, moderate, or delete a listing |
| `GET/POST` | `/api/v1/adminpanel/manage/users/` | List or create seller accounts (create: superuser) |
| `GET/PATCH/DELETE` | `/api/v1/adminpanel/manage/users/{id}/` | Inspect, activate/deactivate, or delete a user (delete: superuser) |
| `GET/POST` | `/api/v1/posts/cats/` | List or create categories |
| `GET/PATCH/DELETE` | `/api/v1/posts/cats/{id}/` | Rename or delete a category |

The dashboard totals and category breakdown are computed in the frontend from these lists.

### Token lifetimes and revocation

Access tokens expire after **15 minutes**, refresh tokens after **1 day**. Refresh
token rotation and blacklisting are enabled (`rest_framework_simplejwt.token_blacklist`),
and both frontends call `POST /api/v1/user/auth/logout` before discarding local
tokens. Every issued access token is tracked, so logout and password changes
revoke all outstanding tokens for that user immediately.
