#!/bin/bash
set -e

BACKUP_HOUR="${BACKUP_HOUR:-2}"
RUN_ON_STARTUP="${RUN_ON_STARTUP:-true}"

log_info() {
    echo "{\"timestamp\":\"$(date -Iseconds)\",\"level\":\"INFO\",\"message\":\"$1\"}"
}

log_warn() {
    echo "{\"timestamp\":\"$(date -Iseconds)\",\"level\":\"WARN\",\"message\":\"$1\"}"
}

log_info "Postgres backup service starting"
log_info "Scheduled backup hour: ${BACKUP_HOUR}:00 UTC daily"

if [ "${RUN_ON_STARTUP}" = "true" ]; then
    log_info "Running initial backup on startup"
    /usr/local/bin/backup.sh || log_warn "Initial backup failed, will retry on schedule"
fi

log_info "Starting backup scheduler (runs daily at ${BACKUP_HOUR}:00 UTC)"

while true; do
    current_hour=$(date -u +%H | sed 's/^0//')
    current_min=$(date -u +%M | sed 's/^0//')
    current_sec=$(date -u +%S | sed 's/^0//')

    now_secs=$((current_hour * 3600 + current_min * 60 + current_sec))
    target_secs=$((BACKUP_HOUR * 3600))

    if [ $now_secs -lt $target_secs ]; then
        wait_secs=$((target_secs - now_secs))
    else
        wait_secs=$((86400 - now_secs + target_secs))
    fi

    wait_hours=$((wait_secs / 3600))
    wait_mins=$(((wait_secs % 3600) / 60))
    log_info "Next backup in ${wait_hours}h ${wait_mins}m (${wait_secs} seconds)"

    sleep $wait_secs

    log_info "Running scheduled backup"
    /usr/local/bin/backup.sh || log_warn "Scheduled backup failed"

    sleep 60
done
EOF

chmod +x services/backup/entrypoint.sh
