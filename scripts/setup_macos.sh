#!/usr/bin/env bash
set -euo pipefail

# Local macOS setup script for the standalone AUTOQMS Dashboard (Frappe Framework v16.63.1)
# Requirements: Python 3.14, Node.js 24, MariaDB 11.8, Redis/Valkey 6+, Yarn, pipx, frappe-bench

FRAPPE_TAG="v16.63.1"
BENCH_DIR="${BENCH_DIR:-$HOME/frappe-bench-autoqms}"
SITE_NAME="${SITE_NAME:-autoqms.localhost}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_REPO_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

echo "=== AUTOQMS Frappe v16 Local macOS Setup ==="
echo "Pinned Frappe tag : $FRAPPE_TAG"
echo "App source path   : $APP_REPO_DIR"
echo "Target bench dir  : $BENCH_DIR"
echo "Target local site : $SITE_NAME"
echo

# 1. Check Homebrew
if ! command -v brew >/dev/null 2>&1; then
  echo "ERROR: Homebrew is required. Install from https://brew.sh and re-run."
  exit 1
fi

# 2. Ensure required Homebrew packages
echo "-> Checking/installing Homebrew dependencies (python@3.14, node@24, mariadb@11.8, redis, yarn, pipx, git)..."
brew list python@3.14 >/dev/null 2>&1 || brew install python@3.14
brew list node@24 >/dev/null 2>&1 || brew install node@24
brew list mariadb@11.8 >/dev/null 2>&1 || brew install mariadb@11.8
brew list redis >/dev/null 2>&1 || brew install redis
brew list yarn >/dev/null 2>&1 || brew install yarn
brew list pipx >/dev/null 2>&1 || brew install pipx
brew list git >/dev/null 2>&1 || brew install git

PYTHON_BIN="$(brew --prefix python@3.14)/bin/python3.14"
NODE24_BIN="$(brew --prefix node@24)/bin"
export PATH="$NODE24_BIN:$HOME/.local/bin:$PATH"

echo "-> Using Python: $($PYTHON_BIN --version)"
echo "-> Using Node.js: $(node -v)"
echo "-> Using Yarn: $(yarn -v)"

# 3. Start background data services
echo "-> Starting MariaDB 11.8 and Redis..."
brew services start mariadb@11.8
brew services start redis

# 4. Ensure project Python 3.14 venv exists and install frappe-bench
if [ ! -d "$APP_REPO_DIR/.venv" ]; then
  echo "-> Creating local Python 3.14 virtual environment at $APP_REPO_DIR/.venv..."
  "$PYTHON_BIN" -m venv "$APP_REPO_DIR/.venv"
fi

if ! command -v bench >/dev/null 2>&1; then
  echo "-> Installing frappe-bench via pipx (Python 3.14)..."
  pipx ensurepath || true
  pipx install frappe-bench --python "$PYTHON_BIN"
fi
echo "-> Bench CLI: $(bench --version)"

# 5. Initialize Frappe Bench pinned to exact tag v16.63.1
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

# 6. Enable developer_mode for local dashboard customization
bench set-config -g developer_mode 1

# 7. Stage a clean git copy (bench get-app requires a Git repo and a path without apostrophes)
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

# 8. Create local site if missing
if [ ! -d "$BENCH_DIR/sites/$SITE_NAME" ]; then
  echo "-> Creating site $SITE_NAME (you will be prompted for MariaDB root password & Admin password)..."
  bench new-site "$SITE_NAME"
fi

# 9. Install app, migrate (with temporary bench Redis), and build frontend assets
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
echo "Start the local server:"
echo "  cd $BENCH_DIR && bench start"
echo
echo "Then open in your browser (login as Administrator):"
echo "  http://$SITE_NAME:8000/desk/autoqms-executive-dashboard"
echo "  http://$SITE_NAME:8000/desk/autoqms-overview"
