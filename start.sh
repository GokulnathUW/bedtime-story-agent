#!/usr/bin/env bash
# Start the story API and the frontend, then open the frontend in a browser.

set -euo pipefail

root=$(cd "$(dirname "$0")" && pwd)
cd "$root"

api_pid=""
web_pid=""

# Stop both servers when this script exits.
cleanup() {
  trap - EXIT INT TERM
  if [[ -n "$api_pid" ]]; then
    kill -TERM -"$api_pid" 2>/dev/null || kill -TERM "$api_pid" 2>/dev/null || true
  fi
  if [[ -n "$web_pid" ]]; then
    kill -TERM -"$web_pid" 2>/dev/null || kill -TERM "$web_pid" 2>/dev/null || true
  fi
  wait 2>/dev/null || true
}
trap cleanup EXIT INT TERM

# Read one value from .env. Other entries, including the API key, stay out of this shell.
env_value() {
  local key=$1
  local line value
  line=$(grep -E "^[[:space:]]*${key}[[:space:]]*=" "$root/.env" | tail -n 1 || true)
  if [[ -z "$line" ]]; then
    printf 'Missing %s in .env\n' "$key" >&2
    exit 1
  fi
  value=${line#*=}
  value=${value#"${value%%[![:space:]]*}"}
  value=${value%"${value##*[![:space:]]}"}
  value=${value%$'\r'}
  if [[ "$value" == \"*\" || "$value" == \'*\' ]]; then
    value=${value:1:${#value}-2}
  fi
  printf '%s' "$value"
}

# Split http://host:port into the host and port the servers should bind.
bind_host() {
  local origin=${1#*://}
  origin=${origin%%/*}
  printf '%s' "${origin%%:*}"
}

bind_port() {
  local url=$1
  local origin=${url#*://}
  origin=${origin%%/*}
  if [[ "$origin" == *:* ]]; then
    printf '%s' "${origin##*:}"
  elif [[ "$url" == https:* ]]; then
    printf '443'
  else
    printf '80'
  fi
}

# Return once the server accepts a connection.
wait_until() {
  local url=$1
  local attempt
  for ((attempt = 1; attempt <= 180; attempt++)); do
    if curl -s -o /dev/null --max-time 2 "$url"; then
      return 0
    fi
    sleep 1
  done
  printf 'Timed out waiting for %s\n' "$url" >&2
  return 1
}

api_url=$(env_value STORY_API_URL)
frontend_url=$(env_value FRONTEND_URL)
api_host=$(bind_host "$api_url")
api_port=$(bind_port "$api_url")
web_host=$(bind_host "$frontend_url")
web_port=$(bind_port "$frontend_url")

# Each server gets its own process group so both can be stopped together.
set -m

uv run uvicorn app:app --host "$api_host" --port "$api_port" &
api_pid=$!

# Install dependencies only when they are missing. Do not rewrite frontend source or lockfiles.
if [[ ! -d "$root/frontend/node_modules" ]]; then
  printf 'Installing frontend dependencies...\n'
  if ! command -v npm >/dev/null 2>&1; then
    printf 'npm is required to start the frontend.\n' >&2
    exit 1
  fi
  (cd "$root/frontend" && npm install --no-save --no-package-lock --no-fund --no-audit)
fi

# Pass the API URL into Vite without writing a file in frontend/.
(
  cd "$root/frontend"
  VITE_STORY_API_URL="$api_url" npm run dev -- --host "$web_host" --port "$web_port" --strictPort
) &
web_pid=$!

wait_until "$api_url/docs"
wait_until "$frontend_url"

printf 'Opening %s\n' "$frontend_url"
if [[ "$(uname)" == "Darwin" ]]; then
  open "$frontend_url"
elif command -v xdg-open >/dev/null 2>&1; then
  xdg-open "$frontend_url"
else
  printf 'Open %s in a browser.\n' "$frontend_url"
fi

wait "$api_pid" "$web_pid"
