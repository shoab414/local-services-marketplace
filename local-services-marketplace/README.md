# SewaSetu: Local Services Marketplace (local development build)

A bilingual (English and Hindi) directory where customers find local service providers by category and area. Customers pay a test-mode fee to unlock contact details. Providers register and pay a registration fee, then an admin approves them.

"SewaSetu" is a working name. The final brand is still to be decided, so change it in one place when it is chosen (`APP_NAME` in `backend/.env`, and the brand text in `frontend/js/main.js` and the footer of each page).

Scope of this build: local development only. There is no cloud deployment and no live payment collection. Payments are simulated and clearly labelled.

## What is included

- **Frontend:** React 18 with React Router, built with Vite. Homepage, search, vendor detail, login and sign-up, vendor registration, customer and vendor dashboard, and an admin console.
- **Backend:** Python FastAPI, SQLAlchemy and PostgreSQL, with JWT authentication, role checks and Pydantic validation.
- **Nearby search:** Customers can use browser location to find the closest provider area. Providers can add a private GPS pin and a nearby landmark; customers see approximate distance and the provider-entered landmark, not the exact pin.
- **Tests:** 32 backend tests covering authentication, privacy of contact data, the unlock rules, payment ownership and idempotency, and the admin workflow.

## Folder layout

```
local-services-marketplace/
├── frontend/                 React (Vite) single-page app
│   ├── index.html
│   ├── package.json, vite.config.js
│   └── src/
│       ├── main.jsx, App.jsx      Entry point and routes
│       ├── context.jsx            Language, login and location state
│       ├── api.js, i18n.js        API client and English/Hindi text
│       ├── components/            Header, BottomNav, Footer, CheckoutModal, VendorCard, RequireAuth
│       ├── pages/                 Home, Services, VendorDetail, Login, Register,
│       │                          VendorRegister, Dashboard, Admin
│       └── styles/                style.css, responsive.css, auth.css
├── backend/                  FastAPI API (unchanged by the React move)
│   ├── app/, tests/, seed.py, requirements.txt
│   └── .env.example          Copy to .env (never commit .env)
├── .gitignore
└── README.md
```

## Setup on Windows (PowerShell)

### 1. Install PostgreSQL

Install PostgreSQL 16 or newer from the official installer, and note the password you set for the `postgres` user.

### 2. Create the database and app user

Open "SQL Shell (psql)" and run:

```sql
CREATE USER app_user WITH PASSWORD 'change_me';
CREATE DATABASE local_services_db OWNER app_user;
CREATE DATABASE local_services_test OWNER app_user;
```

Use a stronger password than `change_me` for anything beyond your own machine.

### 3. Set up the backend

```powershell
cd local-services-marketplace\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Open `backend\.env` and set `JWT_SECRET_KEY` to a long random string and `DATABASE_URL` to match the user and password from step 2.

Create the tables and demo data:

```powershell
python seed.py
```

Run the API:

```powershell
uvicorn app.main:app --reload --port 8000
```

Check it at http://127.0.0.1:8000/api/health and browse the API documentation at http://127.0.0.1:8000/docs.

### 4. Run the frontend (React)

You need Node.js 18 or newer. Install the LTS version from nodejs.org, then open a second PowerShell window:

```powershell
cd local-services-marketplace\frontend
npm install
npm run dev
```

Open http://127.0.0.1:5500. The dev server uses port 5500 because the backend only accepts requests from that address. Bootstrap, Bootstrap Icons and the fonts are bundled by npm, so you only need the internet for the Google Fonts link.

To use GPS search, allow location access in the browser. A provider must save a business GPS pin and landmark in their vendor profile to appear in nearby results; new registrations require this information, and existing owners without a pin are prompted to add one. Exact provider coordinates are not shown to customers.

When a customer chooses **Use my location**, the app sends their coordinates to the OpenStreetMap Foundation's public Nominatim reverse-geocoding service and displays the nearest mapped place name or address with OpenStreetMap attribution. No Google Cloud account or API key is required. The lookup is user-triggered, cached temporarily in backend memory, and rate-limited to no more than one Nominatim request per second per backend process. Search still works with provider-entered landmarks if the lookup has no result or is unavailable. Nominatim is a community service with limited capacity and variable map coverage; review its [usage policy](https://operations.osmfoundation.org/policies/nominatim/) before public or high-volume deployment. For larger usage, use a hosted provider or maintain your own Nominatim instance.

The header location picker and the services-page location filter share the same selection, and customer checkouts use that selected area. The vendor profile can reuse the active GPS fix when you explicitly set its business pin; saved business pins do not change automatically.

To build a production version and serve it on the same port:

```powershell
npm run build
npm run preview
```

### 5. Run the tests

```powershell
$env:TEST_DATABASE_URL = "postgresql+psycopg://app_user:change_me@localhost:5432/local_services_test"
pytest -q
```

The test suite drops and recreates the public schema of the test database, so always point `TEST_DATABASE_URL` at a database used only for testing.

## Test accounts (seed data only)

| Role     | Phone          | Password       |
|----------|----------------|----------------|
| Admin    | +919000000001  | `Admin@12345`  |
| Customer | +919000000002  | `Customer@123` |
| Vendors  | +919000100001 to +919000100072 | `Vendor@123` |

Set `SEED_ADMIN_PASSWORD` and `SEED_CUSTOMER_PASSWORD` before running `seed.py` to use other passwords. Change the admin password before you share the build with anyone.

All demo vendors, phone numbers and business names are fake.

## Core workflows to try

1. **Customer search and unlock:** Open the homepage, pick a category, and check the area selector at the top left. Click "Unlock contact details", confirm the ₹100 test payment, and view the three contacts. A repeat purchase in the same area is refused, so nothing is charged twice.
2. **Vendor onboarding:** Sign up as a provider, fill in the registration form, pay the ₹100 test fee, then wait for approval.
3. **Admin review:** Log in as admin, open "Vendor applications", and approve the new provider. Their profile then appears in search.
4. **Pricing and categories:** Admins can change prices, package size and category names from the admin console. Changes apply to new orders only.

## Business rules and where they live

| Rule | Enforced in |
|---|---|
| Phone numbers and personal contact details never appear in public search or detail responses | `services/presenters.py` (separate public and protected schemas) |
| A contact is returned only if the logged-in customer has an unlock record for that vendor | `routes/vendors.py` (`/contact`) |
| Only confirmed payments can create unlocks, and only for their owner | `services/payments.py`, `services/unlocks.py` |
| A repeat purchase for a vendor already unlocked is not charged | `services/unlock_eligibility.py` |
| An order is refused if fewer providers than the package size remain, so nobody pays for three and gets two | `services/payments.py` |
| Confirming a payment or applying an unlock twice has no extra effect | `services/payments.py`, `services/unlocks.py` |
| Only approved vendors who have paid their fee appear in search | `services/vendor_search.py` |
| Admin actions are logged | `services/audit.py` |

## API overview

| Method and path | Access | Purpose |
|---|---|---|
| GET `/api/health` | Public | Health check |
| POST `/api/auth/register`, POST `/api/auth/login`, GET `/api/auth/me` | Public / logged in | Accounts and tokens |
| GET `/api/services`, GET `/api/services/{slug}` | Public | Categories with English and Hindi labels |
| GET `/api/services/locations/list` | Public | Cities and areas that have approved providers |
| GET `/api/vendors?city=…&service_id=…&area=…` | Public | Search (returns public fields only) |
| GET `/api/vendors/{id}` | Public | Public profile |
| GET `/api/vendors/{id}/contact` | Customer with unlock | Protected contact details |
| POST `/api/vendors/register`, GET and PATCH `/api/vendors/me` | Vendor | Own profile |
| POST `/api/vendors/{id}/report` | Logged in | Report a listing |
| GET `/api/payments/pricing` | Public | Current prices and package size |
| POST `/api/payments/test-order`, POST `/api/payments/test-confirm`, GET `/api/payments/me` | Logged in | Simulated payments (test mode only) |
| POST `/api/unlocks`, GET `/api/customers/me/unlocked` | Customer | Apply a paid package; list unlocked providers |
| `/api/admin/...` | Admin | Vendor approval, categories, pricing, payments, unlocks, reports |

## Decisions still open

These are listed in the project document and are not decided yet. The code handles them as configurable settings or documented defaults:

- **Vendor fee:** whether ₹100 is one-time or recurring. The code treats it as one-time.
- **Package shortfall:** when fewer than three providers exist, the order is refused before payment. Other options (smaller package, waiting list) need a business decision.
- **Login identifier:** phone number is used. Email is optional.
- **Location selection:** No city is preselected. Customers choose a listed city and area or use their current location. The seed script's Haldwani data is demo-only.
- **Default language:** English on first visit. Users can switch to Hindi, and the choice is remembered in the browser.
- **Brand name and logo:** SewaSetu is a placeholder.

## Known limitations

- Database changes are applied with `create_all` at startup. Add Alembic migrations before any shared or production use.
- Payments are simulated. Razorpay integration, webhook verification and refund handling are later phases.
- The frontend has no automated browser tests in this build. The backend tests cover the business rules.
- Vendor identity checks (documents or OTP) are not implemented. Admin review is the only check.
- No cloud hosting, backups or monitoring are configured.
