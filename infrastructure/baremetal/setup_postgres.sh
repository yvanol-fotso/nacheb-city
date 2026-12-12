#!/usr/bin/env bash
set -euo pipefail
U="${POSTGRES_USER:?}"; P="${POSTGRES_PASSWORD:?}"; D="${POSTGRES_DB:-nacheb}"
sudo -u postgres psql -v ON_ERROR_STOP=1 <<SQL
DO \$\$ BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '$U') THEN CREATE ROLE "$U" LOGIN PASSWORD '$P'; END IF;
END \$\$;
SELECT 'CREATE DATABASE "$D" OWNER "$U"' WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '$D')\gexec
SQL
echo "Base prête. DATABASE_URL=postgresql://$U:***@localhost:5432/$D"
