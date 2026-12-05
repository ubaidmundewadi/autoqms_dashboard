# Windows Local Setup Guide — AUTOQMS Dashboard (Frappe v16.63.1)

Frappe Framework v16 (`bench`, `gunicorn`, Redis, Unix sockets, and POSIX process management) does **not** run natively in `cmd.exe` or bare PowerShell. On Windows 10/11, the standard supported local setup is **WSL2 (Windows Subsystem for Linux) with Ubuntu 24.04 LTS**.

Once running inside WSL2, you open the dashboard normally in Chrome or Edge on Windows at `http://localhost:8000/desk/autoqms-executive-dashboard`.

---

## 1. Prerequisites on Windows

1. Open **PowerShell as Administrator** and enable WSL2 + Ubuntu 24.04 (if not already installed):
   ```powershell
   wsl --install -d Ubuntu-24.04
   ```
2. Restart Windows if prompted, launch **Ubuntu 24.04** from the Start menu once, and create your Linux username/password.

---

## 2. Automated Setup (Recommended)

From PowerShell inside this repository folder:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\scripts\setup_windows.ps1
```

Or run the WSL2 script directly inside your **Ubuntu 24.04** terminal:

```bash
cd /mnt/c/<path-to-repo>/autoqms_dashboard
chmod +x scripts/setup_windows_wsl.sh
./scripts/setup_windows_wsl.sh
```

*(Note: For fastest file I/O on WSL2, cloning the repo inside Ubuntu's home directory e.g. `~/autoqms_dashboard` is even faster than `/mnt/c/...`, though both work.)*

### What the Script Installs & Configures
- **Python 3.14** (`ppa:deadsnakes/ppa`)
- **Node.js 24** & **Yarn 1.22+** (via `nvm`)
- **MariaDB 11.8** (official MariaDB 11.8 apt repository, configured with `utf8mb4_unicode_ci`)
- **Redis 6+** (`redis-server`)
- **`frappe-bench`** CLI (installed via `pipx` with Python 3.14)
- **Frappe Framework `v16.63.1`** (`~/frappe-bench-autoqms`), site `autoqms.localhost` (set as default site), `autoqms_dashboard` installed, migrated, assets built, and demo data seeded.

Default local credentials created by the script (overridable via `DB_ROOT_PASSWORD` / `ADMIN_PASSWORD` env vars):
- **MariaDB `root` password:** `root`
- **Frappe Desk Login:** `Administrator` (or `admin@example.com`) / `admin`

---

## 3. Start the Dashboard on Windows

Start the server inside WSL2 (either from PowerShell or from your Ubuntu 24.04 terminal):

```powershell
wsl bash -lc "cd ~/frappe-bench-autoqms && bench start"
```

Open in your Windows browser:
- **Executive Dashboard:** http://localhost:8000/desk/autoqms-executive-dashboard
- **Workspace Overview:** http://localhost:8000/desk/autoqms-overview

*(Using `localhost:8000` works automatically because `bench use autoqms.localhost` and `serve_default_site: true` route `localhost` to `autoqms.localhost` without needing to edit `C:\Windows\System32\drivers\etc\hosts`.)*

---

## 4. Running Tests Inside WSL2

```bash
cd ~/frappe-bench-autoqms
bench --site autoqms.localhost set-config allow_tests true
bench --site autoqms.localhost run-tests --app autoqms_dashboard
```
