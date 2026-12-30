#!/usr/bin/env bash
# Harbor에 올린 이미지를 다시 빌드하지 않고 Docker Hub로 그대로 복사한다. build.sh가 마지막에 부른다.
# 사용법: ./hub.sh 0.6.0
set -euo pipefail
VERSION="${1:?버전을 적어 주세요: ./hub.sh 0.6.0}"
SOURCE="harbor.nurilab.pe.kr/onelink/onelink:$VERSION"
HUB=docker.io/zardkim/onelink
# Docker Hub 로그인은 기본 위치(~/.docker)에 있다.
unset DOCKER_CONFIG
docker buildx imagetools create -t "$HUB:$VERSION" -t "$HUB:latest" "$SOURCE"
