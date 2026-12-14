#!/usr/bin/env bash
# Explicit maintenance action: stops services, restores databases, then restarts.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ "${1:-}" != "--restore-databases" ]]; then
  echo 'Usage: restore.sh --restore-databases (on prepared recovery server)'; exit 2
fi
backup_set="$(restic dump --tag elena-complete latest manifest.json | python3 -c 'import json,sys; print(json.load(sys.stdin)["backup_set"])')"
[[ "$backup_set" =~ ^[0-9]{8}T[0-9]{6}Z$ ]] || exit 2
docker compose stop api worker protocol keycloak asterisk
restic dump --tag "elena-db,set-$backup_set" latest elena.pgdump |
  docker compose exec -T postgres pg_restore --single-transaction --exit-on-error --clean --if-exists --no-owner -U elena -d elena
restic dump --tag "keycloak-db,set-$backup_set" latest keycloak.pgdump |
  docker compose exec -T postgres pg_restore --single-transaction --exit-on-error --clean --if-exists --no-owner -U keycloak -d keycloak
docker compose up -d
