#!/usr/bin/env bash
# amd64·arm64 이미지를 함께 만들어 Harbor에 올리고, 같은 것을 Docker Hub에도 올린다.
# 사용법: ./build.sh 0.6.0
set -euo pipefail
cd "$(dirname "$0")"
export DOCKER_CONFIG="$HOME/.docker-harbor/onelink"

VERSION="${1:-}"
if [[ ! "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  echo "버전을 0.6.0 형식으로 적어 주세요: ./build.sh 0.6.0" >&2
  exit 1
fi
./github-docs.sh
if [[ -n "$(git status --porcelain)" ]]; then
  echo "커밋하지 않은 변경이 있습니다. 커밋한 내용만 배포합니다." >&2
  exit 1
fi
IMAGE=harbor.nurilab.pe.kr/onelink/onelink
# DOCKER_CONFIG를 나누면 이 서버의 멀티 플랫폼 빌더가 보이지 않으므로 원래 위치를 알려 준다.
export BUILDX_CONFIG="${BUILDX_CONFIG:-$HOME/.docker/buildx}"
if docker buildx imagetools inspect "$IMAGE:$VERSION" >/dev/null 2>&1; then
  echo "$VERSION 태그가 이미 있습니다. 새 버전 번호를 쓰세요." >&2
  exit 1
fi

docker buildx build --platform linux/amd64,linux/arm64 \
  --build-arg VERSION="$VERSION" -t "$IMAGE:$VERSION" -t "$IMAGE:latest" --push .

# 실패하면 이 줄만 다시 실행하면 된다.
./hub.sh "$VERSION"
