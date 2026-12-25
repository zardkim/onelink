#!/bin/sh
# /data의 소유자를 맞춘 뒤 일반 사용자 권한으로 실행한다.
set -e
if [ "$(id -u)" = 0 ]; then
  PUID="${PUID:-1000}" PGID="${PGID:-1000}"
  mkdir -p /data
  find /data \( ! -user "$PUID" -o ! -group "$PGID" \) -exec chown -h "$PUID:$PGID" {} +
  exec setpriv --reuid "$PUID" --regid "$PGID" --clear-groups --no-new-privs "$@"
fi
exec "$@"
