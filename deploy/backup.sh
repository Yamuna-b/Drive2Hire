#!/bin/sh
# Run daily from the server scheduler. Backups contain personal data: encrypt off-host copies.
set -eu
umask 077
mkdir -p backups
docker compose --env-file .env -f deploy/compose.production.yaml exec -T postgres pg_dump -U drive2hire -d drive2hire -Fc > "backups/drive2hire-$(date -u +%Y%m%dT%H%M%SZ).dump"
