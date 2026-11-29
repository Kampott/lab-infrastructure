set -e

# services/labid-landing — build context для landing, selfhosted-test — сервер.
# Без `git submodule update --init --recursive` каталоги пустые, и сборка падает.
for mod in selfhosted-test services/labid-landing; do
  if [ -z "$(ls -A "$mod" 2>/dev/null)" ]; then
    echo "ERROR: submodule $mod is not initialized. Run: git submodule update --init --recursive" >&2
    exit 1
  fi
done

mkdir -p volumes/grafana-data volumes/prometheus-data volumes/caddy-data volumes/caddy-config \
         volumes/postgres volumes/vaultwarden volumes/n8n volumes/minio volumes/relay-server volumes/control-plane-uploads volumes/authentik-postgres volumes/authentik-media volumes/authentik-templates \
         volumes/headscale volumes/headplane volumes/derper-certs volumes/uptime-kuma-data \
         volumes/caddy-data/caddy/pki/authorities/local

# Старый оверлей монтировал root.crt как файл, и docker создавал на его месте
# каталог — caddy падал с "is a directory". Сейчас монтируется каталог целиком,
# но старый мусор убираем, иначе он переживёт пересоздание контейнеров.
caddy_pki=volumes/caddy-data/caddy/pki/authorities/local
if [ -d "$caddy_pki/root.crt" ]; then
  echo "removing stale directory $caddy_pki/root.crt left by a file mount"
  rm -rf "$caddy_pki/root.crt"
fi

# Права root у пользователя развёртывания нет, поэтому смену владельца
# выполняем через docker (все операторы состоят в группе docker).
# Группу 1001 (anis) сохраняем — каталоги остаются общими для всех людей.
fix_owner() {
  if [ "$(id -u)" = 0 ]; then
    chown -R "$2" "$1"
  else
    docker run --rm -v "$PWD/$1:/d" alpine chown -R "$2" /d
  fi
}
fix_owner volumes/grafana-data 472:1001
fix_owner volumes/prometheus-data 65534:1001
fix_owner volumes/headscale 1000:1001
fix_owner volumes/headplane 1000:1001
fix_owner volumes/n8n 1000:1001
fix_owner volumes/authentik-postgres 70:70
fix_owner volumes/postgres 999:999