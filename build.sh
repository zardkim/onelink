#!/usr/bin/env bash
# amd64·arm64 이미지를 함께 만들어 Harbor에 올린다.
# 사용법: ./build.sh 0.1.0
set -euo pipefail
cd "$(dirname "$0")"
export DOCKER_CONFIG="$HOME/.docker-harbor/onelink"

VERSION="${1:-}"
if [[ ! "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  echo "버전을 0.1.0 형식으로 적어 주세요: ./build.sh 0.1.0" >&2
  exit 1
fi
IMAGE=harbor.nurilab.pe.kr/onelink/onelink
# DOCKER_CONFIG를 나누면 평소 쓰는 빌더 설정이 보이지 않아 이 프로젝트용으로 하나 둔다.
docker buildx inspect onelink >/dev/null 2>&1 || docker buildx create --name onelink --driver docker-container >/dev/null

docker buildx build --builder onelink --platform linux/amd64,linux/arm64 \
  --build-arg VERSION="$VERSION" -t "$IMAGE:$VERSION" -t "$IMAGE:latest" --push .
