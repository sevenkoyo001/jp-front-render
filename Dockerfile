FROM alpine:3.21
ARG SINGBOX_VER=1.11.15
ARG CADDY_VER=2.9.1
RUN apk add --no-cache python3 ca-certificates curl tar \
 && curl -sL "https://github.com/SagerNet/sing-box/releases/download/v${SINGBOX_VER}/sing-box-${SINGBOX_VER}-linux-amd64.tar.gz" -o /tmp/sb.tgz \
 && tar -xzf /tmp/sb.tgz -C /tmp && mv /tmp/sing-box-*/sing-box /usr/local/bin/sing-box \
 && curl -sL "https://github.com/caddyserver/caddy/releases/download/v${CADDY_VER}/caddy_${CADDY_VER}_linux_amd64.tar.gz" -o /tmp/caddy.tgz \
 && tar -xzf /tmp/caddy.tgz -C /tmp caddy && mv /tmp/caddy /usr/local/bin/caddy \
 && rm -rf /tmp/sb.tgz /tmp/caddy.tgz /tmp/sing-box-*
WORKDIR /app
COPY helper.py entrypoint.sh ./
RUN chmod +x entrypoint.sh
CMD ["./entrypoint.sh"]
