#!/usr/bin/env bash
# Run from webzentrale. RESTIC_REPOSITORY and RESTIC_PASSWORD_FILE are set by the operator.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${RESTIC_REPOSITORY:?Set an external encrypted restic repository}"
: "${RESTIC_PASSWORD_FILE:?Set password file outside the repository}"
mkdir -p runtime/backup
exec 9>runtime/backup/lock
flock -n 9 || exit 0
backup_set="$(date -u +%Y%m%dT%H%M%SZ)"
docker compose exec -T postgres pg_dump -U elena -Fc elena |
  restic backup --stdin --stdin-filename elena.pgdump --tag elena-db --tag "set-$backup_set"
docker compose exec -T postgres pg_dump -U keycloak -Fc keycloak |
  restic backup --stdin --stdin-filename keycloak.pgdump --tag keycloak-db --tag "set-$backup_set"
tar --exclude='runtime/backup' -cf - .env runtime/asterisk runtime/certs runtime/keycloak runtime/turnserver.conf runtime/operator-secrets |
  restic backup --stdin --stdin-filename configuration.tar --tag elena-config --tag "set-$backup_set"
printf '{"backup_set":"%s"}\n' "$backup_set" |
  restic backup --stdin --stdin-filename manifest.json --tag elena-complete
date -u +%FT%TZ > runtime/backup/last-success
