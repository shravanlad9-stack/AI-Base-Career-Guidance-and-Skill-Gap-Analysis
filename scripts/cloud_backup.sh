#!/usr/bin/env bash
set -euo pipefail

# Cloud VM backup script for MySQL (db container) and persistent resume uploads volume.
# Usage: ./scripts/cloud_backup.sh [backup_dir]

BACKUP_DIR="${1:-/var/backups/careerai}"
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
DB_DIR="${BACKUP_DIR}/db"
RESUME_DIR="${BACKUP_DIR}/resumes"

mkdir -p "${DB_DIR}" "${RESUME_DIR}"
chmod 700 "${BACKUP_DIR}" "${DB_DIR}" "${RESUME_DIR}"

if [ -f .env ]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi

: "${DB_NAME:=career_guidance_db}"
: "${DB_USER:?Set DB_USER in .env or environment}"
: "${DB_PASSWORD:?Set DB_PASSWORD in .env or environment}"

# Dump MySQL without exposing password on host command line via MYSQL_PWD inside container
docker compose exec -T -e MYSQL_PWD="${DB_PASSWORD}" db \
  mysqldump -u "${DB_USER}" --single-transaction --routines --triggers --events --set-gtid-purged=OFF "${DB_NAME}" \
  | gzip > "${DB_DIR}/${DB_NAME}_${TIMESTAMP}.sql.gz"

# Archive the Docker uploads_data volume read-only
PROJECT_NAME="$(basename "$(pwd)" | tr '[:upper:]' '[:lower:]' | tr -cd 'a-z0-9_-')"
VOLUME_NAME="${PROJECT_NAME}_uploads_data"
if docker volume inspect "${VOLUME_NAME}" >/dev/null 2>&1; then
  docker run --rm -v "${VOLUME_NAME}:/data:ro" -v "${RESUME_DIR}:/backup" alpine:3.20 \
    tar czf "/backup/resumes_${TIMESTAMP}.tar.gz" -C /data .
else
  echo "Warning: Docker volume ${VOLUME_NAME} not found; skipping resume volume archive." >&2
fi

# Retain backups for 14 days
find "${DB_DIR}" -type f -name "*.sql.gz" -mtime +14 -delete
find "${RESUME_DIR}" -type f -name "*.tar.gz" -mtime +14 -delete

echo "Backup completed at ${TIMESTAMP} in ${BACKUP_DIR}"
