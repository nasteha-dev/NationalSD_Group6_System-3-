# NSD — Analysis, Design Decisions & Architecture

National Schools Master Database & Management System · Somali National University · Group 6
Academic prototype · synthetic data · no live government integration.

## 1. What the System Analysis document requires

| Area (slide) | Requirement | Where it is implemented |
|---|---|---|
| Problem / solution (2) | One secure database for profiles, contacts, locations, buildings, facilities, enrollment, approvals, reporting, AI chatbot | Whole system |
| School records (3) | Register, search, update, contacts & GPS locations | `schools` app, `/schools`, `/schools/new` |
| Infrastructure (3) | Buildings, facilities, conditions | `Building`, `Facility` models, profile tabs |
| Enrollment (3, 8) | Annual (academic-year) student totals | `EnrollmentRecord` (unique per school + year) |
| Approvals (3, 5) | Review important changes; DRAFT → PENDING → REVIEW → APPROVED / RETURN / REJECT; pending changes never alter official data | `approvals` app (`services.py`) |
| Analytics (3) | Dashboards, PDF/Excel reports, AI chatbot | `analytics` + `chatbot` apps |
| Security (3, 4) | Roles, audit, bilingual UI; regional data stays within assigned regions | `accounts.rbac`, `audit`, EN/SO switch, region scoping |
| Users (4) | System Admin, Ministry Officer, Regional Officer, Data Entry Officer | `Role` + `Permission` tables |
| DFD (7) | Authenticate, Manage Schools, Approvals, Reports & AI → D1 Users, D2 Schools, D3 Requests, D4 Analytics | apps `accounts`, `schools`, `approvals`, `analytics`/`chatbot` |
| Data (8) | Permanent unique code `SCH-000001` | `SchoolCodeSequence` (never reused) |
| Architecture (9) | 3-tier: bilingual web UI → Django APIs → MySQL; AI only through secure application APIs | React → DRF → MySQL; AI uses whitelisted tools |
| Priorities (10) | Core MVP first; map, enhanced analytics, online demo after | Core MVP complete; Phase 2 listed in §9 |

## 2. Unclear points and the decisions taken

| # | Ambiguity in the documents | Decision |
|---|---|---|
| 1 | Slide 5 says "Regional user enters data" (DRAFT), slide 4 says Data Entry enters drafts and Regional Officer submits. | Both Data Entry and Regional Officers can create drafts. A Data Entry submission goes to **PENDING** and must be verified by a Regional Officer of the same region. A Regional Officer's own submission is verified automatically (recorded in history) and goes straight to **REVIEW**. |
| 2 | When is the permanent school code generated? | On **approval**. Codes come from a single counter row and are never reused, so a rejected registration never "uses up" a code. Requests have their own reference `REQ-000001`. |
| 3 | Which changes need approval? ("important changes") | **All** changes to official school data (profile, contacts, buildings, facilities, enrollment) — simplest way to guarantee "pending changes never alter official data". |
| 4 | Can a Ministry Officer create data? | No — Ministry decides, it does not enter data (separation of duties). A user can never decide on their own request. |
| 5 | System Admin and approvals | Admin manages accounts, roles, regions and the audit log; Admin has a read-only national view and **cannot** approve. |
| 6 | What makes a duplicate school? | Blocking: same normalised name in the same district (also enforced by a DB unique constraint), an open registration request for the same school, or an email already used by another school. Warning only: very similar name in the district, or shared phone. Checked live in the form, at submit, at regional verification and again at approval. |
| 7 | Two people editing the same record | Only one open request per record. Each request stores the school `version` it was based on; if the official record changed before approval, approval is refused and the request must be returned. |
| 8 | "Delete" of schools | Schools are never deleted; status becomes Inactive/Closed through an approved update. Child records (contacts, buildings, …) can be removed through an approved DELETE request. User accounts are deactivated, never deleted. |
| 9 | Pending items in AI answers | Official statistics use APPROVED records only. The assistant may *count* pending requests ("how many awaiting approval") but never presents pending data as records. |
| 10 | UI designs | The UI follows the 12 Figma screens supplied by Group 6 (colours `#162E71` / `#3F75E0`, Poppins + Inter, seal logo, layouts). Extra items not in the screens (e.g. type/ownership fields, history tab, analytics charts) are added in the same style because the requirements need them. Menu items are still shown per role permission. |

## 3. Three-tier architecture

```
Presentation  React 19 + Tailwind 4 + Recharts (bilingual EN/SO)       frontend/
     │  HTTPS + JSON, JWT bearer token
Application   Django 5.2 + Django REST Framework                         backend/
              accounts · schools · approvals · analytics · chatbot · audit
     │  Django ORM (parameterised SQL only)
Data          MySQL 8 / MariaDB 10.5+  (database: nationalsd_db)
```

## 4. Database (main tables)

```mermaid
erDiagram
  nsd_roles ||--o{ nsd_users : has
  nsd_roles }o--o{ nsd_permissions : grants
  nsd_regions ||--o{ nsd_districts : contains
  nsd_regions ||--o{ nsd_users : "assigned to"
  nsd_regions ||--o{ nsd_schools : in
  nsd_districts ||--o{ nsd_schools : in
  nsd_schools ||--o{ nsd_school_contacts : has
  nsd_schools ||--o{ nsd_buildings : has
  nsd_schools ||--o{ nsd_facilities : has
  nsd_schools ||--o{ nsd_enrollment_records : has
  nsd_schools ||--o{ nsd_approval_requests : "changed by"
  nsd_approval_requests ||--o{ nsd_approval_history : logs
  nsd_users ||--o{ nsd_approval_requests : creates
  nsd_users ||--o{ nsd_audit_logs : performs
  nsd_users ||--o{ nsd_chat_sessions : owns
  nsd_chat_sessions ||--o{ nsd_chat_messages : contains
  nsd_users ||--o{ nsd_reports : generates
```

Key constraints: `nsd_schools.code` unique · (district, normalised name) unique · (region, district name) unique ·
(school, building name), (school, facility type), (school, academic year) unique · all foreign keys `PROTECT`/`CASCADE` as appropriate.
Full DDL: `database/nsd_schema.sql` (generated from the Django migrations).

## 5. Approval workflow rules (backend/approvals/services.py)

R1 pending data never touches official tables · R2 regional scoping · R3 only the creator edits/resubmits/cancels ·
R4 only a Regional Officer of the same region verifies or returns PENDING · R5 only a Ministry Officer decides, only in REVIEW ·
R6 return/reject require a reason · R7 duplicate checks at submit, verify and approve · R8 one open request per record ·
R9 version-conflict check at approval · R10 every step written to approval history and the audit log.

## 6. AI assistant design

1. User question → `/api/chat/sessions/ask/`.
2. With `AI_PROVIDER=anthropic|openai`: the LLM receives the question, the last 8 messages and a list of **14 whitelisted tools**
   (`count_schools`, `count_students`, `schools_by_region`, `pending_approvals`, `schools_with_poor_buildings`, …).
   The LLM can only call these functions with typed arguments — it never sees or writes SQL.
3. Each tool runs a validated ORM query **as the logged-in user** (region scope enforced; approved records only; no personal contact details).
4. Results go back to the LLM, which writes the answer from them (system prompt forbids inventing numbers).
5. Without a key, or if the LLM call fails, a built-in English/Somali intent engine maps the question to the same tools.
6. Retrieval for "how does the system work" questions uses a small knowledge base (`chatbot/knowledge.py`, TF-IDF style) — RAG for documentation, tools for data.
7. Conversation context: sessions/messages are stored; the built-in engine remembers the last region and intent ("what about Bari?").
8. Every question is audit-logged with the tools used.

## 7. Security summary

PBKDF2 password hashing + Django password validators · account lock after 3 failed attempts (admin unlock) ·
JWT access 30 min / refresh 8 h with rotation and blacklist on logout · 30-minute idle sign-out in the UI ·
tokens kept in `sessionStorage` · permission check on every endpoint (`HasPerm`) + region-scoped querysets ·
API throttling (chatbot 60/min) · uniform error responses (no stack traces) · audit log of logins, failures, locks,
all workflow actions, user changes, exports and AI questions.
Backups: schedule `mysqldump nationalsd_db` daily (see README); audit and history tables are append-only by design.

## 8. API overview

| Endpoint | Purpose |
|---|---|
| `POST /api/auth/login/` `logout/` `refresh/` · `GET/PATCH /api/auth/me/` · `POST /api/auth/change-password/` | Authentication & profile |
| `/api/users/` (+ `/{id}/unlock/`) · `/api/roles/` | User & role management (admin) |
| `/api/regions/` · `/api/districts/` | Locations |
| `GET /api/schools/` (search, filter, order, paginate) · `/api/schools/{id}/` · `/{id}/history/` · `POST /api/schools/check-duplicate/` · `/api/schools/choices/` | Official school records |
| `/api/requests/` (+ `submit/`, `verify/`, `decide/`, `cancel/`, `photo/`, `counts/`, `notifications/`) | Approval workflow, proposed photos, bell notifications |
| `/api/buildings/` (+`stats/`) · `/api/facility-overview/` (+`stats/`) · `/api/enrollments/` (+`stats/`) | Cross-school Buildings, Facilities and Enrollment pages |
| `GET /api/dashboard/` | All dashboard statistics |
| `GET /api/reports/` · `/api/reports/{type}/?export=pdf|xlsx` | Reports & export |
| `/api/chat/sessions/` · `POST /api/chat/sessions/ask/` | AI assistant |
| `/api/audit-logs/` | Audit log (admin) |

## 9. Phase 2 (after the Core MVP)

1. Interactive school map (Leaflet + OpenStreetMap using the stored GPS coordinates; filter by condition/type).
2. Enhanced analytics (year-on-year growth, gender parity index, pupil-classroom ratio, infrastructure priority score).
3. Online demonstration deployment (e.g. Django on a VPS/Render + managed MySQL, React build served by Nginx).
