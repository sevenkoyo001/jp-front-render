#!/bin/sh
set -e
PORT="${PORT:-10000}"
if [ -z "$FRONT_UUID" ]; then echo "FRONT_UUID not set"; exit 1; fi
# Render generateValue gives a base64 256-bit string, not a UUID.
# VLESS (sing-box server and Mihomo client) requires RFC 4122 UUID format,
# so normalize deterministically: valid UUID stays as-is, anything else
# becomes uuid5(NAMESPACE_URL, raw). The client config generator applies
# the same normalization to the raw dashboard value.
FRONT_UUID="$(python3 -c '
import os, uuid, sys
raw = os.environ["FRONT_UUID"].strip()
try:
    print(str(uuid.UUID(raw)))
except Exception:
    print(str(uuid.uuid5(uuid.NAMESPACE_URL, raw)))
')"
export FRONT_UUID
cat > /tmp/singbox.json <<JSON
{
  "log": {"level": "warn"},
  "inbounds": [{
    "type": "vless", "tag": "vless-in",
    "listen": "127.0.0.1", "listen_port": 10086,
    "users": [{"uuid": "$FRONT_UUID"}],
    "transport": {"type": "ws", "path": "/front-ws", "max_early_data": 2048, "early_data_header_name": "Sec-WebSocket-Protocol"}
  }],
  "outbounds": [{"type": "direct", "tag": "direct"}]
}
JSON
sing-box check -c /tmp/singbox.json
cat > /tmp/Caddyfile <<CADDY
:$PORT {
	handle /front-ws* {
		reverse_proxy 127.0.0.1:10086
	}
	handle /list {
		reverse_proxy 127.0.0.1:10087
	}
	handle /probe {
		reverse_proxy 127.0.0.1:10087
	}
	handle /health {
		reverse_proxy 127.0.0.1:10087
	}
	handle {
		respond "ok" 200
	}
}
CADDY
python3 /app/helper.py &
sing-box run -c /tmp/singbox.json &
exec caddy run --config /tmp/Caddyfile --adapter caddyfile
