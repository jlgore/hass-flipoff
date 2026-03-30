#!/usr/bin/with-contenv bashio
set -euo pipefail

export PYTHONPATH=/opt/flipoff

exec python3 -m uvicorn app.main:app --host 0.0.0.0 --port 8099
