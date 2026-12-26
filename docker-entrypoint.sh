#!/bin/sh
# /data의 소유자와 권한을 맞춘 뒤 일반 사용자 권한으로 실행한다.
set -e

# 서버가 쓸 폴더와 DB에 실제로 쓸 수 있는지 본다. NAS의 ACL은 표시되는 권한과 다를 수 있어 직접 써 본다.
CHECK='
cd /data || exit 1
for dir in . favicons wallpapers backups; do
  [ ! -d "$dir" ] || { file=$(mktemp "$dir/.write-XXXXXX") && rm -f "$file"; } || exit 1
done
for file in onelink.db onelink.db-wal onelink.db-shm secret.key; do
  [ ! -e "$file" ] || : <>"$file" || exit 1
done'

fail() {
  cat >&2 <<EOF
------------------------------------------------------------
[OneLink] /data 폴더에 쓸 수 없어 시작하지 못했습니다. 사용자 번호: $1
 - 서버에서 이 폴더(기본: docker-compose.yml 옆의 data)의 쓰기 권한을 확인해 주세요.
 - NAS에서는 그 폴더에 쓸 수 있는 사용자의 번호를 .env의 PUID, PGID에 적어 주세요. (확인: id 사용자이름)
 - 디스크가 가득 찼거나 읽기 전용이 아닌지 확인해 주세요.

[OneLink] Cannot start: /data is not writable. User and group ID: $1
 - Check write permission on this folder on the server (default: data, next to docker-compose.yml).
 - On a NAS, set PUID and PGID in .env to a user who can write there. (Check with: id username)
 - Make sure the disk is not full or read-only.
------------------------------------------------------------
EOF
  exit 1
}

if [ "$(id -u)" = 0 ]; then
  PUID="${PUID:-1000}" PGID="${PGID:-1000}"
  as_user() { setpriv --reuid "$PUID" --regid "$PGID" --clear-groups --no-new-privs "$@"; }
  mkdir -p /data
  # 네트워크 폴더처럼 소유자를 바꿀 수 없어도 쓸 수는 있을 수 있으므로, 판단은 아래에서 한다.
  find /data \( ! -user "$PUID" -o ! -group "$PGID" \) -exec chown -h "$PUID:$PGID" {} + || true
  if ! as_user sh -c "$CHECK" 2>/dev/null; then
    # 소유자에게도 쓰기 권한이 없는 폴더(Synology 등의 ACL). chmod를 하면 일반 권한으로 바뀐다.
    echo "[OneLink] /data 폴더의 권한을 고칩니다. / Repairing permissions on /data." >&2
    find /data -type d -exec chmod 755 {} \; || true  # 하위 폴더로 들어가기 전에 고친다
    find /data -type f -exec chmod u+rw,go-w {} + || true
    as_user sh -c "$CHECK" || fail "$PUID:$PGID"
  fi
  exec setpriv --reuid "$PUID" --regid "$PGID" --clear-groups --no-new-privs "$@"
fi
sh -c "$CHECK" || fail "$(id -u):$(id -g)"
exec "$@"
