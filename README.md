# AUTOQMS Dashboard (Standalone Frappe Framework v16 App)

A standalone **Automated Quality Management System (AUTOQMS)** dashboard built on **Frappe Framework v16** (`v16.63.1`), designed to run independently on macOS and integrate later via REST APIs with a separate **Node.js 24.19 / Express** AUTOQMS backend.

<img width="1920" height="1015" alt="image" src="https://github.com/user-attachments/assets/16ec0934-8a61-4a25-b887-aec2224dc464" />


---

## 1. Key Concepts

- **What is Frappe Framework?**  
  Frappe is a full-stack, metadata-driven Python + MariaDB + Redis + JavaScript web framework (the engine behind ERPNext). Instead of writing database migrations, CRUD forms, permissions, REST APIs, and admin dashboards from scratch, you define **DocTypes** (models), **Workspaces**, **Number Cards**, **Dashboard Charts**, **Sidebars**, and **Desk Pages**. Frappe's CLI (`bench`) manages Python virtual environments, MariaDB migrations, background workers, and frontend asset bundling.
- **What is the AUTOQMS Dashboard?**  
  **AUTOQMS** (Automated Quality Management System) tracks core quality operations:
  1. **Quality Inspections (`QMS Inspection`)** — sample sizes, defect counts, auto-calculated defect rates, and pass/fail/hold status.
  2. **Non-Conformances & CAPA (`QMS Non Conformance`)** — severity (`Critical` / `Major` / `Minor`), root cause, corrective/preventive action, due dates, and automatic overdue flagging.
  3. **Quality Audits (`QMS Audit`)** — ISO 9001:2015, IATF 16949, internal SOP, and supplier audit compliance scores and findings.
  4. **Sync Configuration (`QMS Sync Settings`)** — connection settings ready for linking the external Node.js 24.19 / Express AUTOQMS service later.

---

## 2. Pinned Versions & System Requirements

Exact versions are pinned in [`pyproject.toml`](pyproject.toml), [`apps.json`](apps.json), and [`frappe-version.lock.json`](frappe-version.lock.json):

| Component | Required / Pinned Version | Notes |
| --- | --- | --- |
| **Frappe Framework** | **`v16.63.1`** (`version-16` branch) | Pinned via `apps.json`, `frappe-version.lock.json`, and `[tool.bench.frappe-dependencies]` (`>=16.63.1,<17.0.0`) |
| **Python** | **3.14** (`>=3.14,<3.15`) | Required by Frappe v16 (`python@3.14` on macOS) |
| **Node.js** | **24** (Frappe asset builds) | Separate from your AUTOQMS Node.js **24.19** / Express app |
| **Yarn** | **1.22+** | Required by `bench` for Desk asset builds |
| **MariaDB** | **11.8** | Configured with `utf8mb4` / `utf8mb4_unicode_ci` |
| **Redis / Valkey** | **6+** | Cache, Socket.IO realtime updates, and RQ background jobs |
| **OS** | **macOS** (local dev only) | No production deployment included |

---

## 3. Architecture Overview

```mermaid
flowchart LR
    Express["Existing / WIP AUTOQMS App<br/>(Node.js 24.19 / Express)<br/>Runs Separately"]
    API["Frappe Whitelisted REST API<br/>(/api/method/autoqms_dashboard.api.v1.*)"]
    DocTypes["Frappe DocTypes & MariaDB 11.8<br/>(QMS Inspection, NCR, Audit, Sync Settings)"]
    UI["Frappe v16 Desk UI<br/>(Executive Dashboard + Workspace Overview)"]

    Express -. "Token-Authenticated REST Sync<br/>(Connected Later)" .-> API
    API --> DocTypes
    DocTypes --> UI
```

Out of the box, the app runs **100% standalone** with zero dependency on the Node.js/Express app and seeds sample QMS records on install (`autoqms_dashboard.install.after_install`).

---

## 4. Repository Structure

```text
.
├── README.md
├── SETUP_MACOS.md                  # Detailed macOS installation & troubleshooting guide
├── SETUP_WINDOWS.md                # Windows local setup guide (WSL2 + Ubuntu 24.04 LTS)
├── pyproject.toml                  # Python 3.14 + Frappe >=16.63.1,<17.0.0 constraints
├── apps.json                       # Bench app manifest pinning frappe tag v16.63.1
├── frappe-version.lock.json        # Machine-readable runtime & Frappe version lockfile
├── scripts/
│   ├── setup_macos.sh              # Automated macOS local setup script
│   ├── setup_windows.ps1           # Windows PowerShell launcher (invokes WSL2 setup)
│   ├── setup_windows_wsl.sh        # Automated WSL2 Ubuntu 24.04 setup script
│   └── validate_app.py             # Offline Python 3.14 syntax & metadata validator
└── autoqms_dashboard/
    ├── hooks.py                    # App metadata, v16 add_to_apps_screen, scheduler, after_install
    ├── install.py                  # Auto-seeds demo data on fresh install
    ├── modules.txt                 # Registers the AUTOQMS module
    ├── api/
    │   └── v1.py                   # REST APIs (health_check, summary, ingest_*, seed/clear)
    ├── tests/
    │   └── test_api.py             # Integration tests (Frappe v16 IntegrationTestCase)
    └── autoqms/
        ├── sidebar/                # Frappe v16 native module Sidebar
        ├── workspace/              # Native Workspace with Number Cards & Dashboard Charts
        ├── number_card/            # 4 standard Number Cards
        ├── dashboard_chart/        # 4 standard Dashboard Charts
        ├── page/
        │   └── autoqms_executive_dashboard/  # Primary interactive Executive Dashboard
        └── doctype/
            ├── qms_inspection/
            ├── qms_non_conformance/
            ├── qms_audit/
            └── qms_sync_settings/
```

---

## 5. How to Run Locally (macOS & Windows)

- **macOS:** See **[SETUP_MACOS.md](SETUP_MACOS.md)** or run `./scripts/setup_macos.sh`.
- **Windows (via WSL2 Ubuntu 24.04):** See **[SETUP_WINDOWS.md](SETUP_WINDOWS.md)** or run `.\scripts\setup_windows.ps1` in PowerShell.

### macOS Quick Start

```bash
chmod +x scripts/setup_macos.sh
./scripts/setup_macos.sh
```

The script:
1. Installs required Homebrew dependencies (`python@3.14`, `node@24`, `mariadb@11.8`, `redis`, `yarn`, `pipx`, `git`).
2. Starts MariaDB 11.8 and Redis.
3. Installs `frappe-bench` via `pipx` using Python 3.14.
4. Initializes `~/frappe-bench-autoqms` pinned to Frappe **`v16.63.1`**.
5. Stages a clean Git copy of `autoqms_dashboard`, installs it into the bench, creates local site `autoqms.localhost`, runs `bench migrate`, builds frontend assets, and seeds demo QMS data.

> **macOS MariaDB `root` note:** On a fresh Homebrew `mariadb@11.8` install, `root@localhost` may reject TCP/socket connections with `Access denied (1698)`. If `bench new-site` fails at that prompt, set a local `root` password once using your Homebrew user socket and re-run `./scripts/setup_macos.sh`:
> ```bash
> mariadb -e "ALTER USER 'root'@'localhost' IDENTIFIED VIA mysql_native_password USING PASSWORD('root'); CREATE USER IF NOT EXISTS 'root'@'127.0.0.1' IDENTIFIED BY 'root'; GRANT ALL PRIVILEGES ON *.* TO 'root'@'127.0.0.1' WITH GRANT OPTION; FLUSH PRIVILEGES;"
> ```

### Step 2: Start the Local Server

```bash
export PATH="/opt/homebrew/opt/node@24/bin:$HOME/.local/bin:$PATH"
cd ~/frappe-bench-autoqms
bench start
```

### Step 3: Open the Dashboard

Log in with `Administrator` (or `admin@example.com`) and the password you set during `bench new-site`:
- **Executive Dashboard (Primary View):** `http://autoqms.localhost:8000/desk/autoqms-executive-dashboard`
- **Workspace Overview (Native Cards & Charts):** `http://autoqms.localhost:8000/desk/autoqms-overview`

---

## 6. Integrating with the Node.js 24.19 / Express AUTOQMS App (via APIs)

When your colleague is ready to connect the Express backend to this Executive Dashboard:

### Step 1: Generate a Frappe API Token
1. Open Frappe Desk -> search **User** -> open **Administrator** (or a dedicated integration user).
2. Expand **API Access** -> click **Generate Keys**.
3. Save the generated **`API Key`** and **`API Secret`**.

Every request from Express uses standard Frappe Token Auth:
```text
Authorization: token <api_key>:<api_secret>
```

### Step 2: Clear Demo Seed Data (Optional)
Before pushing live production/staging QMS records from Express:
- Either click **Menu (`⋯`) -> Clear Demo Data** on the Executive Dashboard page, **or**
- Call `POST http://autoqms.localhost:8000/api/method/autoqms_dashboard.api.v1.clear_demo_data`.

### Step 3: Available REST API Endpoints (`autoqms_dashboard/api/v1.py`)

All `ingest_*` endpoints perform **idempotent upserts** using `external_id` (falling back to `inspection_code` / `ncr_code` / `audit_code`), so re-sending an event from Express safely updates the existing record instead of creating duplicates.

| Method & Endpoint | Purpose |
| --- | --- |
| `GET /api/method/autoqms_dashboard.api.v1.health_check` | Verify connectivity, app version, and pinned Frappe version |
| `GET /api/method/autoqms_dashboard.api.v1.get_dashboard_summary?department=All&days=90` | Fetch aggregated KPIs, chart series, and recent items |
| `POST /api/method/autoqms_dashboard.api.v1.ingest_inspection` | Upsert a `QMS Inspection` record |
| `POST /api/method/autoqms_dashboard.api.v1.ingest_non_conformance` | Upsert a `QMS Non Conformance` (NCR/CAPA) record |
| `POST /api/method/autoqms_dashboard.api.v1.ingest_audit` | Upsert a `QMS Audit` record |

#### Example Payloads

**1. `POST /api/method/autoqms_dashboard.api.v1.ingest_inspection`**
```json
{
  "payload": {
    "external_id": "exp-insp-4021",
    "inspection_code": "INSP-2026-4021",
    "title": "CNC Housing Dimensional Check",
    "inspection_type": "In-Process",
    "status": "Passed",
    "department": "Machining",
    "product_or_line": "Line A - Servo Housing",
    "batch_number": "LOT-A412",
    "inspector_name": "A. Patel",
    "inspection_date": "2026-12-05",
    "sample_size": 100,
    "defect_count": 2,
    "notes": "Within +/-0.02mm tolerance"
  }
}
```
*(Valid `inspection_type`: `Incoming`, `In-Process`, `Final`, `Calibration`. Valid `status`: `Pending`, `Passed`, `Failed`, `Hold`. `defect_rate` is calculated automatically by Frappe.)*

**2. `POST /api/method/autoqms_dashboard.api.v1.ingest_non_conformance`**
```json
{
  "payload": {
    "external_id": "exp-ncr-908",
    "ncr_code": "NCR-2026-908",
    "title": "SMT Reflow Zone 4 Drift",
    "severity": "Critical",
    "category": "Process Deviation",
    "status": "Open",
    "department": "Electronics",
    "assigned_to_name": "M. Silva",
    "reported_date": "2026-12-05",
    "due_date": "2026-12-12",
    "root_cause": "Thermocouple offset +9C",
    "capa_action": "Replace probe and lock SPC threshold",
    "linked_inspection": "INSP-2026-4021"
  }
}
```
*(Valid `severity`: `Critical`, `Major`, `Minor`. Valid `category`: `Material Defect`, `Process Deviation`, `Equipment`, `Documentation`, `Supplier`. Valid `status`: `Open`, `In Progress`, `Verification`, `Closed`, `Overdue`.)*

**3. `POST /api/method/autoqms_dashboard.api.v1.ingest_audit`**
```json
{
  "payload": {
    "external_id": "exp-aud-12",
    "audit_code": "AUD-2026-012",
    "audit_title": "Q4 ISO 9001 Internal Audit",
    "audit_standard": "ISO 9001:2015",
    "status": "Completed",
    "department": "Assembly",
    "lead_auditor": "L. Gomez",
    "scheduled_date": "2026-12-01",
    "completed_date": "2026-12-02",
    "compliance_score": 94.5,
    "findings_count": 2,
    "summary": "Minor work instruction update required."
  }
}
```

### Step 4: Sample Node.js 24.19 / Express Client Helper

Drop this helper into your Express service (Node.js 24 has native `fetch`):

```javascript
const FRAPPE_BASE_URL = process.env.FRAPPE_URL || "http://autoqms.localhost:8000";
const FRAPPE_TOKEN = `${process.env.FRAPPE_API_KEY}:${process.env.FRAPPE_API_SECRET}`;

export async function pushToAutoQMS(methodName, payload) {
  const res = await fetch(`${FRAPPE_BASE_URL}/api/method/autoqms_dashboard.api.v1.${methodName}`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `token ${FRAPPE_TOKEN}`,
    },
    body: JSON.stringify({ payload }),
  });

  if (!res.ok) {
    const errText = await res.text();
    throw new Error(`Frappe API error (${res.status}): ${errText}`);
  }
  return res.json();
}

// Example usage inside an Express route after saving an inspection:
// await pushToAutoQMS("ingest_inspection", {
//   external_id: String(inspection.id),
//   inspection_code: inspection.code,
//   title: inspection.title,
//   inspection_type: "Final",
//   status: inspection.passed ? "Passed" : "Failed",
//   department: inspection.department,
//   inspection_date: "2026-12-05",
//   sample_size: inspection.sampleSize,
//   defect_count: inspection.defectCount,
// });
```

Once records are pushed, refreshing `/desk/autoqms-executive-dashboard` (or clicking **Refresh**) immediately reflects the live data from Express.

---

## 7. Customizing KPI Tiles & Running Tests

- **Adding/editing KPI tiles:** Update `get_dashboard_summary` in [`autoqms_dashboard/api/v1.py`](autoqms_dashboard/api/v1.py) and `render_kpis` in [`autoqms_executive_dashboard.js`](autoqms_dashboard/autoqms/page/autoqms_executive_dashboard/autoqms_executive_dashboard.js).
- **Offline repo validation:**
  ```bash
  /opt/homebrew/opt/python@3.14/bin/python3.14 scripts/validate_app.py
  ```
- **Frappe integration tests:**
  ```bash
  cd ~/frappe-bench-autoqms
  bench --site autoqms.localhost set-config allow_tests true
  bench --site autoqms.localhost run-tests --app autoqms_dashboard
  ```
