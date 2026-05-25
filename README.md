# ASETT CMS — Showcase Prototype

A rebuild of CMS's Administrative Simplification Enforcement and Testing
Tool (ASETT) for HIPAA complaint intake. This prototype demonstrates a
modern UX for guest complaint filing plus an authenticated reviewer
workflow with email verification, MFA, attachment handling, and full audit
trails.

This README is written so you can clone the repo and run the full stack on
your own laptop in 15-30 minutes.

---

## Table of Contents

1. [What this is](#what-this-is)
2. [Stack](#stack)
3. [Prerequisites](#prerequisites)
4. [Setup — from clone to running app](#setup--from-clone-to-running-app)
5. [Verifying it works](#verifying-it-works)
6. [How to use the app](#how-to-use-the-app)
7. [Project structure](#project-structure)
8. [Common issues](#common-issues)
9. [Sharing the running app externally](#sharing-the-running-app-externally)
10. [Security and scope notes](#security-and-scope-notes)

---

## What this is

Two workflows under one app:

**Guest complaint filing** (no account required) — A 7-step wizard. Pick
a complaint type, attach files, enter complainant + filed-against-entity
details, review, submit. Receive a tracking ID like `CM-26-00007`.

**Reviewer workflow** (account + MFA required) — Log in, see a dashboard
of submitted complaints, filter by status, open a complaint's detail page,
download the attachments, and take an intake decision (Approve for Intake
/ Deny for Intake / Needs More Info). Every status change is logged with
who made it and when.

Designed to look and feel like an HHS/CMS property, using the CMS Design
System (the same component library that powers HealthCare.gov,
Medicare.gov, and CMS.gov).

---

## Stack

**Frontend**
- React 18.3.1 + Vite (build tool)
- `@cmsgov/design-system` 13.2.0 — federal-government design system
- React Router for navigation
- Native `fetch` with a small custom API client
- Plain JavaScript with JSX (no TypeScript)

**Backend**
- FastAPI 0.136 on Python 3.12
- SQLAlchemy 2.0 (async) + asyncmy MySQL driver
- MySQL 8.0
- JWT auth (separate access, refresh, and guest token secrets)
- Argon2 password hashing
- Jinja2 email templates
- SMTP (MailHog for local dev, Gmail/SendGrid/etc for real delivery)

**Infrastructure**
- Docker Compose for MySQL + MailHog + phpMyAdmin
- FastAPI serves the built frontend at the same origin as the API

---

## Prerequisites

You'll need:

- **macOS, Linux, or Windows with WSL2** (Mac instructions below; Linux is
  nearly identical; Windows users should use WSL2)
- **Docker Desktop** — installed and running
  ([download](https://www.docker.com/products/docker-desktop/))
- **Python 3.12** with `pip`
  - Mac: `brew install python@3.12`
  - Or download from [python.org](https://www.python.org/downloads/)
- **Node 18+** with `npm`
  - Mac: `brew install node`
  - Or download from [nodejs.org](https://nodejs.org/)
- **Git** (you have it if you cloned this repo)

Verify everything is installed:

```bash
docker --version          # Docker version 24.x or higher
docker compose version    # Docker Compose version 2.x
python3 --version         # Python 3.12.x
node --version            # v18.x or higher
npm --version             # 9.x or higher
```

---

## Setup — from clone to running app

Roughly 5 phases. Each one builds on the last. Don't skip steps.

### Phase 1: Clone

```bash
git clone https://github.com/drsh0755/asett-cms.git
cd asett-cms
```

### Phase 2: Configure environment

```bash
cp .env.example .env
```

Open `.env` in your editor. Fill in:

#### Database password

Pick a strong password. Use the same value in `docker-compose.yml` if you
customize the MySQL service. For convenience, the default
`docker-compose.yml` uses environment variables that reference `.env`, so
just changing it in `.env` is enough.

```
DB_PASSWORD=<your strong password>
```

#### JWT secrets — three of them, all different

Generate each with:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(64))"
```

Run the command **three separate times**. Paste each output as:

```
JWT_SECRET=<first output>
JWT_REFRESH_SECRET=<second output>
JWT_GUEST_SECRET=<third output>
```

These must be unique per-environment and never shared.

#### SMTP — pick one option

**Option A: MailHog (recommended for local dev)**

Emails are captured locally — they don't leave your machine. View them
at http://localhost:8025.

```
SMTP_HOST=localhost
SMTP_PORT=1025
SMTP_USER=
SMTP_PASSWORD=
SMTP_USE_TLS=false
SMTP_FROM_EMAIL=noreply@example.com
SMTP_FROM_NAME=ASETT Notifications
```

**Option B: Gmail SMTP (for real email delivery)**

Requires a Gmail account with 2-Step Verification on, and a generated App
Password ([instructions](https://support.google.com/accounts/answer/185833)).

```
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=<your gmail address>
SMTP_PASSWORD=<16-char Gmail App Password, no spaces>
SMTP_USE_TLS=true
SMTP_FROM_EMAIL=<same as SMTP_USER>
SMTP_FROM_NAME=ASETT Notifications
```

Note: Option B sends real emails. First emails often land in spam. If you
plan to send to multiple recipients, watch Gmail's daily send limits
(~100/day on free accounts).

### Phase 3: Start the infrastructure stack

```bash
docker compose up -d
```

This brings up:

- **MySQL 8.0** on port 3306
- **MailHog** on ports 1025 (SMTP) + 8025 (web UI)
- **phpMyAdmin** on port 8080 (web-based DB browser)

Verify everything started:

```bash
docker compose ps
```

All three services should say `Up`. Wait ~20 seconds for MySQL to be
fully ready before proceeding.

### Phase 4: Set up and start the backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate           # On Windows: venv\Scripts\activate
pip install --upgrade pip
pip install -r requirements.txt
```

Initialize the database schema. The repo includes SQL files in
`database/init/` that run on first MySQL container start, so the schema
should already be created. Verify:

```bash
docker exec asett-mysql mysql -u <your DB user> -p<your DB password> \
  asett_db -e "SHOW TABLES;"
```

You should see ~25 tables. If not, the init SQL didn't run — see "Common
issues" below.

Apply any migrations not in the init SQL (if applicable):

```bash
# Migrations live in database/migrations/ and are also run automatically
# on container init. To re-run manually if needed:
docker exec -i asett-mysql mysql -u <user> -p<pass> asett_db \
  < ../database/migrations/001_lookup_tables_seed.sql
docker exec -i asett-mysql mysql -u <user> -p<pass> asett_db \
  < ../database/migrations/002_guest_staging_and_sequences.sql
```

Seed lookup tables (complaint types, statuses, transaction types, etc.):

```bash
python -m scripts.seed_lookups
```

Create the `reviewer` role and a demo reviewer account:

```bash
python -m scripts.seed_reviewer
```

This creates a single reviewer at `reviewer@example.com` with password
`ReviewerDemo!2026`. Override with `--email` and `--password` flags or
set `REVIEWER_EMAIL` / `REVIEWER_PASSWORD` env vars.

Optionally create additional reviewers by editing
`backend/scripts/seed_reviewers.py` (replace the placeholder REVIEWERS
list), then:

```bash
python -m scripts.seed_reviewers
```

Start the backend:

```bash
uvicorn app.main:app --host 127.0.0.1 --port 4000 --reload
```

You should see logs like:

```
INFO:     Will watch for changes in these directories: [...]
INFO:     Uvicorn running on http://127.0.0.1:4000 (Press CTRL+C to quit)
INFO:     Started reloader process
INFO:     Started server process
INFO:     Application startup complete.
```

Leave this terminal running.

### Phase 5: Build and serve the frontend

In a new terminal:

```bash
cd frontend
npm install
npm run build
```

The build creates a `frontend/dist/` directory. FastAPI is configured to
serve these static files at the same origin as the API, so the frontend
and backend appear as one app on port 4000.

For development with hot reload, use the Vite dev server instead:

```bash
npm run dev
# Dev server runs at http://localhost:3000
# Proxies /api/v1/* to backend at port 4000 (see vite.config.js)
```

---

## Verifying it works

Open http://127.0.0.1:4000 in a browser.

You should see the ASETT landing page with two paths:

- "File a complaint" → guest wizard
- "Sign in to review" (or similar) → reviewer login at `/admin`

Walk through one guest complaint submission to verify the full pipeline:

1. Click "File a complaint"
2. Pick a complaint type → next
3. Pick a transaction type → next
4. Upload a small PDF or .docx (this verifies attachment storage works)
5. Fill complainant required fields → next
6. Fill filed-against-entity required fields → next
7. Review → submit
8. Note the tracking ID

Then verify the reviewer workflow:

1. Go to http://127.0.0.1:4000/admin
2. Sign in with the reviewer credentials from Phase 4
3. Check your inbox (MailHog at http://localhost:8025 if using Option A,
   real email if Option B) for the 6-digit MFA code
4. Enter the code → land on the dashboard
5. Click your test complaint
6. Confirm all sections render and the attachment Download button works
7. Click "Approve for Intake", add a note, submit
8. Confirm the status updates and Status History gains a new entry

If all of the above works, you've reproduced the full app.

---

## How to use the app

### As a guest filer

http://127.0.0.1:4000 → "File a complaint"

The 7-step wizard guides you through the submission. Red asterisks mark
required fields. The Review step lets you go back and edit before
committing. After submission, save your tracking ID — that's how you'd
follow up.

### As a reviewer

http://127.0.0.1:4000/admin

Log in with email + password. After password verification, a 6-digit MFA
code is sent to your inbox. Enter it to complete sign-in.

The dashboard shows all complaints with filters for status (Received,
Approve for Intake, Deny for Intake, Needs More Info) and sort by date.
Click any complaint to view its details.

The detail page shows the complaint data, complainant + FAE info,
attachments (with Download), and the full status history. If the
complaint is in Received status, three action buttons appear: Approve for
Intake, Deny for Intake, Needs More Info. Each prompts for optional
review notes that are recorded in the status history.

Decisions are one-way by design — once an action is taken, the action
panel locks. This matches the regulatory model where reversing intake
decisions requires a separate supervisor workflow (not in this prototype).

---

## Project structure

```
asett-cms/
├── .env.example              # Environment template — copy to .env
├── .gitignore
├── README.md                 # This file
├── docker-compose.yml        # MySQL + MailHog + phpMyAdmin
├── database/
│   ├── init/                 # SQL run on first container start
│   │   ├── 01-schema.sql
│   │   └── 02-seed.sql
│   └── migrations/           # Incremental schema changes
├── backend/
│   ├── app/
│   │   ├── api/v1/           # FastAPI routers (endpoints)
│   │   ├── core/             # Config, security, dependencies
│   │   ├── db/               # SQLAlchemy session, base
│   │   ├── email_templates/  # MFA + verification email HTML
│   │   ├── models/           # SQLAlchemy models, one per table
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   └── main.py           # FastAPI app setup, CORS, frontend serving
│   ├── scripts/              # Seed scripts, test utilities
│   │   ├── seed_lookups.py
│   │   ├── seed_reviewer.py
│   │   ├── seed_reviewers.py
│   │   └── test_smtp.py
│   ├── uploads/              # User-uploaded files (gitignored)
│   └── requirements.txt
└── frontend/
    ├── src/
    │   ├── admin/            # Reviewer dashboard + detail
    │   ├── guest/            # 7-step complaint wizard
    │   ├── hooks/            # Custom React hooks
    │   ├── api.js            # HTTP client
    │   └── auth.js           # Token management
    ├── vite.config.js
    └── package.json
```

---

## Common issues

### "Cannot connect to MySQL"

Most likely: MySQL container isn't ready yet. Wait 20-30 seconds after
`docker compose up -d`, then try again. Check with `docker compose logs
asett-mysql | tail`.

If MySQL is up but rejecting your password: check that `DB_PASSWORD` in
`.env` matches what `docker-compose.yml` uses for `MYSQL_PASSWORD`.

### "No module named scripts.X"

Run scripts as Python modules (with `-m`), not as files:

```bash
# Correct:
python -m scripts.seed_reviewer

# Incorrect:
python scripts/seed_reviewer.py
```

This matters because the scripts import from the `app` package.

### Schema not initialized after `docker compose up`

Sometimes Docker doesn't pick up the init SQL on a re-used volume. To
force a fresh init:

```bash
docker compose down -v          # WARNING: deletes all DB data
docker compose up -d
```

Wait 30 seconds, then verify with `SHOW TABLES;`.

### Reviewer MFA email never arrives

- **Option A (MailHog):** Open http://localhost:8025. The email should
  appear there immediately.
- **Option B (Gmail):** Check spam folder first. If not there, run
  `python backend/scripts/test_smtp.py <your-email>` to test SMTP in
  isolation.

### Frontend shows blank page after `npm run build`

Check the uvicorn log for an error serving `frontend/dist/index.html`.
The most common cause is FastAPI not knowing where to find the built
files — see `app/main.py` for the static-file mount.

### CORS errors when accessing the API from another origin

Add the origin to `CORS_ORIGINS` in `.env` (comma-separated), restart
backend.

---

## Sharing the running app externally

For temporary external access (demos, remote testing) without deploying
to a real host, use [ngrok](https://ngrok.com/):

```bash
brew install ngrok                    # Or download from ngrok.com
ngrok config add-authtoken <token>    # One-time setup
ngrok http 4000
```

ngrok prints a `https://<random>.ngrok-free.app` URL. Share that.

Caveats:

- Your laptop must stay awake while the URL is in use
- Free-tier URLs change every time ngrok restarts
- Free tier has a 1 GB/month bandwidth limit (plenty for testing)
- First-time visitors see an ngrok "you are visiting an ngrok page"
  warning — they click "Visit Site" and proceed
- Add the ngrok URL to `CORS_ORIGINS` in `.env` if API calls fail with
  CORS errors

For real deployment with a stable URL, use a host like Render, Railway,
Fly.io, or AWS. Not covered in this README.

---

## Security and scope notes

This is a **showcase prototype**, not a production deployment.

### What's implemented for security

- Argon2 password hashing
- JWT with separate secrets for access, refresh, and guest tokens
- MFA on every reviewer login
- Email verification flow for guests
- Lockout after configurable failed login attempts
- All status changes audited with user + timestamp
- Files stored with generated names (not original) to prevent
  path-traversal attacks
- CORS allowlist configurable per environment
- SQLAlchemy parameterized queries (no string interpolation)

### Known omissions

- No password change UI — reset passwords by editing the seed script and
  running `--reset-passwords`
- No virus scanning on uploads
- No rate limiting on auth endpoints
- File storage is local disk; production should use S3 or equivalent
- No "reopen decision" workflow with supervisor approval
- USPS address validation, NPPES org autocomplete not implemented
- No pagination on the reviewer dashboard (degrades past ~200 complaints)

### If you deploy this to a real environment

Don't, without first:

1. Rotating all secrets (JWT, SMTP, DB)
2. Switching to a managed database with automated backups
3. Switching to a transactional email provider with proper SPF/DKIM/DMARC
4. Adding rate limiting (e.g. `slowapi` middleware on auth endpoints)
5. Adding virus scanning (e.g. ClamAV) on uploads before storage
6. Implementing the missing security items above
7. Threat-modeling the full request lifecycle and addressing what falls out

This prototype is a starting point, not a destination.

---

## License

Prototype. Not licensed for production or redistribution.
