# Bazaro

Bazaro is a full-stack classifieds marketplace built with **Django REST Framework** and **React + Vite**. It has two front ends that share one API:

- **Storefront** (`/`) — browse listings, filter by category, search, sign up as a seller, manage your profile, and post listings.
- **Admin console** (`/admin.html`) — a staff-only app for moderating listings, managing seller accounts, and organizing categories.

> **AI usage:** Only 1% of this project was written by AI.

## Features

### Storefront
- Browse the approved-listing feed with pagination ("Load more")
- Search listings by title and filter by category
- View full listing details
- Register as a seller (accounts start inactive until approved by an admin)
- Sign in with JWT authentication and stay signed in across page reloads
- Edit profile information or change password
- Create listings with an image upload; listings appear publicly after admin approval
- View your own listings and their approval status

### Admin console
- Dashboard overview with listing, account, category, and pending-listing totals
- Listings page: search, filter by status/category, inspect details, approve or unapprove listings, and delete listings
- Users page: search, filter by active/inactive status, activate or deactivate accounts, inspect a seller's listings, and (as superuser) create or delete users
- Categories page: create, rename, and delete categories with per-category listing counts

### Backend & security
- Role-based permissions for users, owners, staff, and superusers
- JWT access/refresh authentication with refresh rotation and token blacklisting
- Server-side logout endpoint that revokes the refresh token and the current access token
- Password changes immediately invalidate existing access and refresh tokens
- Rate limiting on API requests
- Pagination on all list endpoints that can grow over time
- Automated backend tests and CI pipeline

## Tech Stack

| Layer | Tools |
| --- | --- |
| Backend | Python, Django, Django REST Framework, SimpleJWT (`token_blacklist`), Pillow |
| Database | SQLite (development) |
| Frontend | React, Vite, Lucide icons, plain CSS |
| API testing | Postman collection in `postman/` |
| CI | GitHub Actions (backend tests + frontend build) |

## Project Structure

```text
Bazaro/
├── Bazaro/                 # Django project settings, URLs, pagination
├── accounts/               # User auth, JWT logout/revocation, profile API
├── adminpanel/             # Staff-only moderation and account management API
├── posts/                  # Listings, categories, feed, seed_demo command
├── frontend/
│   ├── src.jsx             # Storefront app
│   ├── admin/              # Admin console app (React components)
│   ├── index.html          # Storefront entry
│   └── admin.html          # Admin console entry
├── postman/                # Ready-to-import API collection
├── media/                  # Uploaded listing images (local development)
├── .github/workflows/ci.yml
├── manage.py
└── README.md
```

## Getting Started

### Prerequisites

- Python 3.12+
- Node.js 22+
- npm

### 1. Backend

```powershell
# from the project root
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install "Django>=5.2,<6" "djangorestframework>=3.16,<4" "djangorestframework-simplejwt>=5.5,<6" "Pillow>=11,<13"
python manage.py migrate
python manage.py runserver
```

On macOS/Linux, activate the virtualenv with `source .venv/bin/activate`.

The API is served at `http://127.0.0.1:8000/api/v1/`.

Optional: create a staff/superuser account for the admin console:

```powershell
python manage.py createsuperuser
```

### 2. Frontend

```powershell
cd frontend
npm install
npm run dev
```

Vite prints the dev URL (usually `http://localhost:5173`). Both apps are available from the same server:

- Storefront: `http://localhost:5173/`
- Admin console: `http://localhost:5173/admin.html`

The Vite dev server proxies `/api` requests to `http://127.0.0.1:8000`, so both apps talk to the Django API from the same origin during development.

### Production build

```powershell
cd frontend
npm run build
```

This writes `dist/index.html` (storefront), `dist/admin.html` (admin console), and hashed assets to `frontend/dist/`.

## Admin Console

Sign in with a Django **staff** or **superuser** account. The console includes:

- **Overview** — listing, account, and category totals plus recent submissions.
- **Listings** — search/filter by status or category, inspect details, approve or move a listing back to pending, and delete listings.
- **Users** — search and filter by account status, activate or deactivate accounts, inspect a seller's listings, and (as a superuser) create or delete users.
- **Categories** — create, rename, and delete categories, with per-category listing counts.

### Account activation

Signups created through the storefront start **inactive** and cannot sign in until an admin activates them from **Users → Inactive → Activate**. The same toggle can block an existing account again. Use the status filter to find accounts that are awaiting activation.

## API Overview

Base URL: `http://127.0.0.1:8000/api/v1/`

### Authentication

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/api/v1/user/auth/login` | Obtain access and refresh tokens |
| `POST` | `/api/v1/user/auth/refresh` | Rotate refresh token and get a new access token |
| `POST` | `/api/v1/user/auth/logout` | Revoke the refresh token and current access token (authenticated) |

### Users

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `POST` | `/api/v1/user/manage/` | Register a seller account |
| `GET` | `/api/v1/user/manage/{id}/` | Read your own profile |
| `PATCH` | `/api/v1/user/manage/{id}/` | Update your own profile or password |
| `DELETE` | `/api/v1/user/manage/{id}/` | Delete your own account |

### Listings and categories

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/v1/posts/feed/` | Public feed of approved listings |
| `GET` | `/api/v1/posts/feed/{id}/` | Public detail of an approved listing |
| `GET/POST` | `/api/v1/posts/manage/` | List or create your own listings |
| `GET/PATCH/DELETE` | `/api/v1/posts/manage/{id}/` | Read, update, or delete your own listing |
| `GET/POST` | `/api/v1/posts/cats/` | List or create categories (create: superuser) |
| `GET/PATCH/DELETE` | `/api/v1/posts/cats/{id}/` | List, rename, or delete categories (write: superuser) |

### Admin API

All admin endpoints require a JWT access token for a staff/superuser account.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET/POST` | `/api/v1/adminpanel/manage/posts/` | List or create listings |
| `GET/PATCH/DELETE` | `/api/v1/adminpanel/manage/posts/{id}/` | Inspect, moderate, or delete a listing |
| `GET/POST` | `/api/v1/adminpanel/manage/users/` | List or create seller accounts (create: superuser) |
| `GET/PATCH/DELETE` | `/api/v1/adminpanel/manage/users/{id}/` | Inspect, activate/deactivate, or delete a user (delete: superuser) |
| `GET` | `/api/v1/adminpanel/summary/` | Listing/account/category totals for the dashboard |

A ready-to-import Postman collection is included in `postman/`.

## Authentication and Sessions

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

## Testing

Run the backend test suite:

```powershell
python manage.py check
python manage.py test
```

Run the frontend production build check:

```powershell
cd frontend
npm run build
```

The same checks run automatically in GitHub Actions on pull requests and pushes to `main` (`.github/workflows/ci.yml`).
