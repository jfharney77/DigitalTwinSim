# The assembled static site behind Caddy. scripts/deploy_railway.sh puts this
# file beside site/ and uploads the two; nothing is built on Railway.
FROM caddy:2-alpine
COPY Caddyfile /etc/caddy/Caddyfile
COPY site /srv
