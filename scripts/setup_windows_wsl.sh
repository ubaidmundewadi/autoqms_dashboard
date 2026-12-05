#!/usr/bin/env bash
set -euo pipefail

# Windows (WSL2 Ubuntu 24.04 LTS) setup script for the standalone AUTOQMS Dashboard
# Pinned stack: Frappe Framework v16.63.1, Python 3.14, Node.js 24, MariaDB 11.8, Redis 6+

FRAPPE_TAG="v16.63.1"
BENCH_DIR="${BENCH_DIR:-$HOME/frappe-bench-autoqms}"
SITE_NAME="${SITE_NAME:-autoqms.localhost}"
DB_ROOT_PASSWORD="${DB_ROOT_PASSWORD:-root}"
ADMIN_PASSWORD="${ADMIN_PASSWORD:-admin}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_REPO_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

echo "=== AUTOQMS Frappe v16 Windows (WSL2 Ubuntu) Setup ==="
echo "Pinned Frappe tag : $FRAPPE_TAG"
echo "App source path   : $APP_REPO_DIR"
echo "Target bench dir  : $BENCH_DIR"
echo "Target local site : $SITE_NAME"
echo

if [ "$(id -u)" -eq 0 ]; then
  echo "ERROR: Do not run this script as root. Run as your normal WSL2 Ubuntu user (with sudo access)."
  exit 1
fi

# 1. Base packages & build dependencies
echo "-> Updating apt and installing base packages..."
sudo apt-get update -y
sudo apt-get install -y \
  git curl rsync wget gnupg lsb-release ca-certificates \
  software-properties-common build-essential pkg-config \
  libffi-dev libssl-dev libmysqlclient-dev xvfb libfontconfig \
  redis-server pipx

# 2. Python 3.14 (via deadsnakes PPA on Ubuntu 24.04)
if ! command -v python3.14 >/dev/null 2>&1; then
  echo "-> Installing Python 3.14..."
  sudo add-apt-repository -y ppa:deadsnakes/ppa
  sudo apt-get update -y
  sudo apt-get install -y python3.14 python3.14-dev python3.14-venv
fi
PYTHON_BIN="$(command -v python3.14)"
echo "-> Using Python: $($PYTHON_BIN --version)"

# 3. Node.js 24 & Yarn (via nvm)
export NVM_DIR="${NVM_DIR:-$HOME/.nvm}"
if [ ! -s "$NVM_DIR/nvm.sh" ]; then
  echo "-> Installing nvm and Node.js 24..."
  curl -fsSL https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.4/install.sh | bash
fi
# shellcheck source=/dev/null
. "$NVM_DIR/nvm.sh"
nvm install 24
nvm use 24
nvm alias default 24
if ! command -v yarn >/dev/null 2>&1; then
  npm install -g yarn
fi
echo "-> Using Node.js: $(node -v)"
echo "-> Using Yarn: $(yarn -v)"

# 4. MariaDB 11.8
if ! command -v mariadb >/dev/null 2>&1 || ! mariadb --version | grep -q "11\.8"; then
  echo "-> Adding MariaDB 11.8 repository and installing MariaDB..."
  curl -LsS https://r.mariadb.com/downloads/mariadb_repo_setup | sudo bash -s -- --mariadb-server-version="mariadb-11.8"
  sudo apt-get update -y
  sudo apt-get install -y mariadb-server mariadb-client libmariadb-dev
fi

echo "-> Configuring MariaDB utf8mb4 encoding..."
sudo tee /etc/mysql/mariadb.conf.d/99-frappe.cnf >/dev/null <<'EOF'
[mysqld]
character-set-client-handshake = FALSE
character-set-server = utf8mb4
collation-server = utf8mb4_unicode_ci

[mysql]
default-character-set = utf8mb4
EOF

sudo service mariadb start || sudo systemctl start mariadb
sudo service redis-server start || sudo systemctl start redis-server

# Ensure root password works over both socket and 127.0.0.1 for local bench setup
sudo mariadb -e "ALTER USER 'root'@'localhost' IDENTIFIED VIA mysql_native_password USING PASSWORD('${DB_ROOT_PASSWORD}'); CREATE USER IF NOT EXISTS 'root'@'127.0.0.1' IDENTIFIED BY '${DB_ROOT_PASSWORD}'; GRANT ALL PRIVILEGES ON *.* TO 'root'@'127.0.0.1' WITH GRANT OPTION; FLUSH PRIVILEGES;"

# 5. Project venv & frappe-bench CLI (Python 3.14)
if [ ! -d "$APP_REPO_DIR/.venv" ]; then
  echo "-> Creating local Python 3.14 virtual environment at $APP_REPO_DIR/.venv..."
  "$PYTHON_BIN" -m venv "$APP_REPO_DIR/.venv" || true
fi

export PATH="$HOME/.local/bin:$PATH"
if ! command -v bench >/dev/null 2>&1; then
  echo "-> Installing frappe-bench via pipx (Python 3.14)..."
  pipx ensurepath || true
  pipx install frappe-bench --python "$PYTHON_BIN"
fi
echo "-> Bench CLI: $(bench --version)"

# 6. Initialize Frappe Bench pinned to v16.63.1
if [ ! -d "$BENCH_DIR" ]; then
  echo "-> Initializing bench at $BENCH_DIR with Frappe $FRAPPE_TAG..."
  bench init "$BENCH_DIR" \
    --frappe-path https://github.com/frappe/frappe.git \
    --frappe-branch "$FRAPPE_TAG" \
    --python "$PYTHON_BIN"
else
  echo "-> Bench directory already exists at $BENCH_DIR (skipping bench init)."
fi

cd "$BENCH_DIR"
bench set-config -g developer_mode 1

# 7. Stage a clean Git copy into /tmp/autoqms_dashboard and get-app
if [ ! -d "$BENCH_DIR/apps/autoqms_dashboard" ]; then
  echo "-> Installing autoqms_dashboard into bench..."
  STAGE_PARENT="$(mktemp -d /tmp/autoqms-stage.XXXXXX)"
  STAGE_REPO="$STAGE_PARENT/autoqms_dashboard"
  trap 'rm -rf "$STAGE_PARENT"' EXIT
  mkdir -p "$STAGE_REPO"
  rsync -a --exclude '.venv' --exclude 'venv' --exclude '.git' --exclude '__pycache__' "$APP_REPO_DIR/" "$STAGE_REPO/"
  git -C "$STAGE_REPO" init -q
  git -C "$STAGE_REPO" add -A
  git -C "$STAGE_REPO" -c user.name="AUTOQMS Setup" -c user.email="setup@autoqms.local" commit -q -m "Initial standalone AUTOQMS Dashboard"
  bench get-app "file://$STAGE_REPO"
fi

# 8. Create site if missing
if [ ! -d "$BENCH_DIR/sites/$SITE_NAME" ]; then
  echo "-> Creating site $SITE_NAME..."
  bench new-site "$SITE_NAME" \
    --db-root-username root \
    --db-root-password "$DB_ROOT_PASSWORD" \
    --admin-password "$ADMIN_PASSWORD"
  bench use "$SITE_NAME"
fi

# 9. Install app, migrate (with temporary bench Redis), and build assets
echo "-> Installing autoqms_dashboard on $SITE_NAME..."
redis-server config/redis_cache.conf --daemonize yes
redis-server config/redis_queue.conf --daemonize yes
sleep 1
bench --site "$SITE_NAME" install-app autoqms_dashboard || true
bench --site "$SITE_NAME" migrate
bench build --app autoqms_dashboard
bench --site "$SITE_NAME" clear-cache
redis-cli -p 13000 shutdown || true
redis-cli -p 11000 shutdown || true

echo
echo "=== Setup Complete! ==="
echo "Start the local server inside WSL2:"
echo "  cd $BENCH_DIR && bench start"
echo
echo "Then open in your Windows browser (login: Administrator / $ADMIN_PASSWORD):"
echo "  http://localhost:8000/desk/autoqms-executive-dashboard"
echo "  http://localhost:8000/desk/autoqms-overview"
