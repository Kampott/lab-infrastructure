#!/usr/bin/env bash
set -e
set -a
source .env
set +a

# Список подставляемых переменных берётся из самого шаблона: скрипту не нужно
# знать, какие именно переменные в нём используются.
render() {
  local vars
  vars=$(grep -o '\${[A-Za-z_][A-Za-z_0-9]*}' "$1" | sort -u | tr '\n' ' ')
  envsubst "$vars" < "$1" > "$2"
}

render services/caddy/Caddyfile.template services/caddy/Caddyfile
render services/relay/relay.toml.template services/relay/relay.toml
render services/headscale/headscale/config.yaml.template services/headscale/headscale/config.yaml
render services/headscale/headscale/derp.yaml.template services/headscale/headscale/derp.yaml
render services/headscale/headplane/config.yaml.template services/headscale/headplane/config.yaml

for template in services/authentik/blueprints/*.template; do
  render "$template" "${template%.template}"
done

echo "Rendered Caddyfile + relay.toml + headscale/headplane configs + DERP map + authentik blueprints"
