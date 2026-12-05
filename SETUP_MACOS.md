# Local macOS Setup Guide — AUTOQMS Dashboard (Frappe v16.63.1)

This guide walks through setting up the standalone **AUTOQMS Dashboard** locally on macOS using the exact pinned Frappe Framework v16 stack.

---

## 1. Prerequisites & Pinned Stack

| Requirement | Pinned / Minimum Version |
| --- | --- |
| **Frappe Framework** | `v16.63.1` (`version-16` branch) |
| **Python** | `3.14` (`python@3.14`) |
| **Node.js** | `24` (`node@24`) |
| **Yarn** | `1.22+` |
| **MariaDB** | `11.8` (`mariadb@11.8`) |
| **Redis / Valkey** | `6+` (`redis` or `valkey`) |
| **Bench CLI** | `frappe-bench` (installed with Python 3.14 via `pipx`) |

> **Note:** On macOS, if you also have newer Python (e.g., 3.15) or Node (e.g., 26) installed globally via Homebrew, explicitly point `pipx` / `bench` / `PATH` to **Python 3.14** and **Node.js 24** as shown below.

---

## 2. Install System Dependencies via Homebrew

```bash
xcode-select --install  # If Command Line Tools are not installed yet

brew install git python@3.14 node@24 yarn mariadb@11.8 redis pipx
```

*(If you prefer Valkey instead of Redis 6+, install `valkey` via `brew install valkey` and start `brew services start valkey`.)*

### Verify Python 3.14 and Node.js 24 Paths

```bash
$(brew --prefix python@3.14)/bin/python3.14 --version   # Should show Python 3.14.x
export PATH="$(brew --prefix node@24)/bin:$PATH"
node -v                                                # Should show v24.x.x
yarn -v                                                # Should show 1.22.x+
```

---

## 3. Configure & Start MariaDB 11.8 and Redis

1. Start MariaDB and Redis:
   ```bash
   brew services start mariadb@11.8
   brew services start redis
   ```
2. Secure MariaDB and set a `root` password:
   ```bash
   mariadb-secure-installation
   ```
3. Ensure `utf8mb4` character set is configured in `/opt/homebrew/etc/my.cnf` (Apple Silicon) or `/usr/local/etc/my.cnf` (Intel):
   ```ini
   [mysqld]
   character-set-client-handshake = FALSE
   character-set-server = utf8mb4
   collation-server = utf8mb4_unicode_ci

   [mysql]
   default-character-set = utf8mb4
   ```
   Then restart MariaDB:
   ```bash
   brew services restart mariadb@11.8
   ```

---

## 4. Virtual Environments & Frappe Bench CLI (Python 3.14)

This setup uses **isolated Python 3.14 virtual environments** so nothing touches your system Python (e.g., 3.15):

1. **Repo `.venv` (already created at `./.venv`):**  
   A Python 3.14 virtual environment for running local repo tools like `scripts/validate_app.py`:
   ```bash
   source .venv/bin/activate
   python scripts/validate_app.py
   ```
   *(If recreating from scratch: `$(brew --prefix python@3.14)/bin/python3.14 -m venv .venv`)*

2. **Frappe Bench CLI (`pipx` isolated venv) + Bench Runtime `env/`:**  
   Install `frappe-bench` in its own `pipx` venv pointing to Python 3.14:
   ```bash
   pipx ensurepath
   pipx install frappe-bench --python "$(brew --prefix python@3.14)/bin/python3.14"
   bench --version
   ```
   When you run `bench init` in Step 5, `bench` automatically creates a dedicated Python 3.14 virtual environment inside `~/frappe-bench-autoqms/env/` for Frappe v16.63.1 and `autoqms_dashboard`.

---

## 5. Initialize Frappe v16.63.1 Bench & Install `autoqms_dashboard`

1. Initialize a new bench pinned to exact Frappe tag **`v16.63.1`**:
   ```bash
   export PATH="$(brew --prefix node@24)/bin:$PATH"

   bench init ~/frappe-bench-autoqms \
     --frappe-path https://github.com/frappe/frappe.git \
     --frappe-branch v16.63.1 \
     --python "$(brew --prefix python@3.14)/bin/python3.14"
   ```
2. Enter the bench directory and enable Developer Mode:
   ```bash
   cd ~/frappe-bench-autoqms
   bench set-config -g developer_mode 1
   ```
3. Stage a clean Git copy of this app (required because `bench get-app` expects a Git repository and a directory name matching `autoqms_dashboard` without apostrophes) and add it to the bench:
   ```bash
   STAGE_DIR="/tmp/autoqms_dashboard"
   rm -rf "$STAGE_DIR"
   rsync -a --exclude '.venv' --exclude '.git' --exclude '__pycache__' "/Users/ubaidmundewadi/Desktop/hannan's_project/" "$STAGE_DIR/"
   git -C "$STAGE_DIR" init
   git -C "$STAGE_DIR" add -A
   git -C "$STAGE_DIR" -c user.name="AUTOQMS Setup" -c user.email="setup@autoqms.local" commit -m "Initial AUTOQMS Dashboard"
   bench get-app "file://$STAGE_DIR"
   ```
4. Create a local site (enter your MariaDB root password and choose an `Administrator` password when prompted):
   ```bash
   bench new-site autoqms.localhost
   ```
5. Install the app, run migrations, and build frontend assets:
   ```bash
   bench --site autoqms.localhost install-app autoqms_dashboard
   bench --site autoqms.localhost migrate
   bench build --app autoqms_dashboard
   bench --site autoqms.localhost clear-cache
   ```

---

## 6. Run Locally & Open the Dashboard

Start all Frappe local processes (web server, Redis cache/queue, background workers, Socket.IO):

```bash
cd ~/frappe-bench-autoqms
bench start
```

Open your browser:
- **Executive Dashboard:** http://autoqms.localhost:8000/desk/autoqms-executive-dashboard
- **Workspace Overview:** http://autoqms.localhost:8000/desk/autoqms-overview

Sign in with username **`Administrator`** and the password you chose during `bench new-site`.

---

## 7. Running Tests & Validation

### Offline Repository Validation (No Bench Required)

From inside this repo directory:

```bash
/opt/homebrew/opt/python@3.14/bin/python3.14 scripts/validate_app.py
```

### Full Frappe Integration Tests (Inside Bench)

```bash
cd ~/frappe-bench-autoqms
bench --site autoqms.localhost set-config allow_tests true
bench --site autoqms.localhost run-tests --app autoqms_dashboard
```

---

## 8. Troubleshooting on macOS

- **MariaDB root access denied during `bench new-site`:**  
  Ensure MariaDB is running (`brew services list`) and if `mariadb-secure-installation` enabled `unix_socket` auth, run `sudo mariadb` and grant password auth for `root@localhost` or use the exact root password you configured.
- **`mysqlclient` build errors during `bench init`:**  
  Install `pkg-config` and `mariadb-connector-c` (`brew install pkg-config mariadb-connector-c`) and retry `bench init`.
- **Wrong Node.js version during `bench build`:**  
  Verify `node -v` outputs `v24.x.x` in the active terminal before running `bench build` or `bench start`.
- **Blank Desk page or cached assets after editing JS/HTML:**  
  Run `bench build --app autoqms_dashboard && bench --site autoqms.localhost clear-cache`.
