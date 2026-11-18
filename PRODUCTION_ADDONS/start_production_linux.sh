#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../QMS_Project"
python3 server_production.py --proxy --nobrowser
