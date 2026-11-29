#!/bin/bash
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-/backups}"
LATEST="${BACKUP_DIR}/${POSTGRES_DB}_latest.sql.gz"

log_info() {
    echo "{\"timestamp\":\"$(date -Iseconds)\",\"level\":\"INFO\",\"message\":\"$1\"}"
}

log_error() {
    echo "{\"timestamp\":\"$(date -Iseconds)\",\"level\":\"ERROR\",\"message\":\"$1\"}" >&2
}

if [ ! -f "$LATEST" ]; then
    log_error "No latest backup found at $LATEST"
    exit 1
fi

log_info "Verifying backup integrity: $LATEST"

if gzip -t "$LATEST" 2>/dev/null; then
    log_info "Gzip integrity check passed"
else
    log_error "Gzip integrity check failed"
    exit 1
fi

log_info "Backup verification passed"
