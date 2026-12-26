# National Schools Master Database & Management System (NSD)

Somali National University · Systems Analysis and Design · **Group 6**
Academic prototype — synthetic data, not connected to any live Somali government database.

React + Tailwind (frontend) · Django REST Framework (backend) · MySQL (database) · AI assistant connected to approved records.

---

## Hagaha degdegga ah (Soomaali) — tallaabo tallaabo

> Tallaabo kasta hal mar samee. Haddii tallaabo ay khalad keento, jooji oo eeg qaybta **Dhibaatooyinka** ee hoose.

**A. Waxyaabaha loo baahan yahay**
1. Ku rakib **Python 3.10** ama ka sareeya.
2. Ku rakib **Node.js 20.19** ama ka sareeya.
3. Ku rakib **MySQL 8** (ama MariaDB 10.5+). Haddii aad isticmaasho XAMPP, eeg qoraalka XAMPP ee hoose.

**B. Database-ka samee**
1. Fur phpMyAdmin (ama MySQL).
2. Samee database cusub oo la yiraahdo `nationalsd_db` (collation: `utf8mb4_unicode_ci`).

**C. Backend-ka (Django)**
1. Fur terminal, gal galka `backend`:  `cd backend`
2. Samee deegaan Python:  `python -m venv venv`
3. Daar deegaanka — Windows: `venv\Scripts\activate` · Mac/Linux: `source venv/bin/activate`
4. Ku rakib maktabadaha:  `pip install -r requirements.txt`
5. Koobiyeey faylka dejinta: Windows `copy .env.example .env` · Mac/Linux `cp .env.example .env`
6. Fur `.env` oo geli `DB_USER` iyo `DB_PASSWORD` ee MySQL-kaaga.
7. Samee miisaska:  `python manage.py migrate`
8. Ku shub xogta tijaabada:  `python manage.py seed_demo`
9. Kici server-ka:  `python manage.py runserver`  → ha xirin daaqaddan.

**D. Frontend-ka (React)** — fur terminal **cusub**
1. `cd frontend`
2. `npm install`
3. `npm run dev`
4. Browser-ka ku fur: **http://localhost:5173**

**E. Gal nidaamka** — waxaad geli kartaa email-ka ama username-ka. Furaha sirta ee isticmaalayaasha tijaabada: `Nsd@2026demo`
`admin` · `ministry` · `regional.banaadir` · `dataentry.banaadir` (eeg liiska buuxa ee hoose).

---

## 1. Features (Core MVP — complete)

| Module | What works |
|---|---|
| Authentication & users | JWT login/logout, password hashing, **lock after 3 failed attempts**, admin unlock, idle sign-out, profile & password change, user management, roles & permissions |
| Roles | Data Entry Officer · Regional Officer · Ministry Officer · System Administrator — each with its own permissions; regional users only see their region |
| Schools | Registration wizard (profile, GPS, contacts, buildings, facilities, enrollment), live **duplicate detection**, permanent codes `SCH-000001`, search / filter / sort / paginate, school profiles |
| Buildings & facilities | Condition, maintenance status, inspection date; facility availability and condition, linked to each school |
| Enrollment | Per academic year (boys, girls, disability, teachers), unique per school and year, statistics by school and region |
| Approval workflow | Draft → Pending (regional verification) → Ministry review → Approved / Returned / Rejected, change diff vs. official record, full history, **pending changes never overwrite official data** |
| Dashboard | KPIs and charts from the live database: schools by region, ownership, types, building conditions, enrollment trend & by region, facilities, approvals, recent updates |
| Reports | National, regional, directory, enrollment, buildings & facilities, approvals — filterable, preview, **PDF and Excel export** |
| AI assistant | Natural-language questions in English and Somali, answered only from approved database records through whitelisted query tools; role and region aware; conversation history |
| Audit | Logins, failures, locks, every workflow step, user changes, exports and AI questions |
| UI | Follows the Group 6 Figma design (navy sidebar with Ministry seal, Poppins/Inter, blue #3F75E0): Login, Dashboard, Schools directory (photo cards), School details (tabs + map), Registration & workflow, Facilities, Buildings, Enrollment, Approvals, Reports + AI, Chatbot, Users, Settings · EN/SO switch, notifications bell, responsive |
| School photos | Upload a photo with a registration or profile change; it becomes official only after approval |

Design decisions, requirement traceability, ERD and API list: **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)**.
Tests and results: **[docs/TESTING.md](docs/TESTING.md)**.

## 2. Requirements

| Tool | Version |
|---|---|
| Python | 3.10 or newer |
| Node.js | 20.19+ or 22.12+ |
| MySQL / MariaDB | MySQL 8.0.11+ or MariaDB 10.5+ (Django 5.2 requirement) |

**XAMPP note:** open phpMyAdmin and look at the server version. If it shows **MariaDB 10.4**, Django 5.2 will refuse to connect.
Either install MySQL 8 Community Server (and stop XAMPP's MySQL so port 3306 is free), or update XAMPP to a version that ships MariaDB 10.5+.
For a quick look without MySQL you can set `DB_ENGINE=sqlite` in `.env` (testing only).

## 3. Project structure

```
nsd/
├── backend/                  Django project
│   ├── config/               settings, urls, pagination, error handler
│   ├── accounts/             users, roles, permissions, login/lockout, RBAC
│   ├── schools/              regions, districts, schools, contacts, buildings, facilities, enrollment
│   │   └── management/commands/seed_demo.py   synthetic sample data
│   ├── approvals/            approval requests, history, workflow rules (services.py)
│   ├── analytics/            dashboard queries, reports, PDF/Excel export
│   ├── chatbot/              AI assistant: safe tools, LLM engines, knowledge base
│   ├── audit/                audit log
│   ├── tests/                42 automated API tests
│   ├── requirements.txt
│   └── .env.example
├── frontend/                 React + Vite + Tailwind + Recharts
│   └── src/ api/ context/ components/ pages/
├── database/nsd_schema.sql   MySQL DDL generated from the migrations (reference)
├── docs/                     ARCHITECTURE.md, TESTING.md
└── e2e/run.py                browser end-to-end test (Playwright)
```

## 4. Installation (detailed)

### 4.1 MySQL
```sql
CREATE DATABASE nationalsd_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
-- optional dedicated user:
CREATE USER 'nsd'@'localhost' IDENTIFIED BY 'choose-a-password';
GRANT ALL PRIVILEGES ON nationalsd_db.* TO 'nsd'@'localhost';
GRANT ALL PRIVILEGES ON test_nationalsd_db.* TO 'nsd'@'localhost';   -- for running tests
```

### 4.2 Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate            # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                # Windows: copy .env.example .env
# edit .env → DB_USER, DB_PASSWORD (and DJANGO_SECRET_KEY)
python manage.py migrate            # creates all tables + roles & permissions
python manage.py seed_demo          # 18 regions, 71 districts, ~200 schools, users, requests
python manage.py runserver          # http://127.0.0.1:8000
```
Useful commands:
- Reload demo data from scratch: `python manage.py seed_demo --reset`
- Different demo password: `python manage.py seed_demo --reset --password "YourPass#2026"`
- Create your own administrator: `python manage.py createsuperuser` (gets the System Administrator role)
- Django admin site: http://127.0.0.1:8000/admin/

### 4.3 Frontend
```bash
cd frontend
npm install
npm run dev                         # http://localhost:5173  (API calls are proxied to :8000)
npm run build                       # production build in dist/
```
If the backend runs on another address set `VITE_BACKEND_URL=http://host:port` before `npm run dev`,
or `VITE_API_URL=https://host/api` for a production build (see `frontend/.env.example`).

### 4.4 AI assistant
Works out of the box with `AI_PROVIDER=none` (built-in English/Somali engine, no internet needed).
For an LLM, set in `backend/.env` and restart the backend:
```
AI_PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-...
```
or `AI_PROVIDER=openai` with `OPENAI_API_KEY` (and `OPENAI_BASE_URL` for any OpenAI-compatible server).
In every mode the model can only call the whitelisted, permission-checked query tools in `chatbot/tools.py`; it never runs SQL.
If the LLM is unreachable the assistant falls back to the built-in engine automatically.

## 5. Demo accounts (password `Nsd@2026demo`)

| Username | Role | Region |
|---|---|---|
| `admin` | System Administrator | National |
| `ministry`, `ministry2` | Ministry Officer | National |
| `regional.banaadir` / `regional.bari` | Regional Officer | Banaadir / Bari |
| `dataentry.banaadir` / `dataentry.bari` / `dataentry.bay` | Data Entry Officer | Banaadir / Bari / Bay |

Email login also works, e.g. `ministry@nsd.example.so`, `dataentry_banaadir@nsd.example.so`.
The six schools from the Figma design (Hanti-Wadaag, Wiil Waal, Yaasiin Cismaan, Howlwadaag, 21 November, 11-ka Janaayo) are seeded first
(SCH-000001 … SCH-000006) with the photos from the design; all their figures are synthetic.

Suggested demo: sign in as `dataentry.banaadir` → Register school → submit; sign in as `regional.banaadir` → Approvals → My queue → Verify;
sign in as `ministry` → Approvals → Approve → the school appears with a new `SCH-` code and in the dashboard; ask the AI assistant
"How many schools are registered in Banaadir?".

## 6. Running the tests
```bash
cd backend
python manage.py test tests          # 42 tests (uses a temporary test database)
```
Browser end-to-end test (optional, needs both servers running and `pip install playwright && playwright install chromium`):
```bash
python manage.py seed_demo --reset
python ../e2e/run.py
```

## 7. Backups
```bash
mysqldump -u root -p --single-transaction nationalsd_db > backup_$(date +%F).sql     # backup
mysql -u root -p nationalsd_db < backup_2026-12-20.sql                               # restore
```
Schedule the backup daily (Windows Task Scheduler / cron). Keep copies off the server.

## 8. Troubleshooting

| Problem | Fix |
|---|---|
| `NotSupportedError: MariaDB 10.5 or later is required` | XAMPP's MariaDB is too old — see the XAMPP note in §2. |
| `Access denied for user` | Wrong `DB_USER` / `DB_PASSWORD` in `backend/.env`. |
| `Unknown database 'nationalsd_db'` | Create the database (§4.1). |
| Frontend shows "Cannot reach the server" | The Django server is not running on port 8000. |
| Account locked | Sign in as `admin` → Users → Unlock, or run `python manage.py seed_demo --reset`. |
| `Schools already exist` when seeding | Use `python manage.py seed_demo --reset`. |
