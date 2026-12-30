#!/usr/bin/env bash
# GitHub에서 보이는 README와 설치 파일을 .github에 만든다. 원본은 루트의 파일이고, 이미지만 Docker Hub 것으로 바꾼다.
# GitHub은 .github/README.md를, Gitea는 루트의 README.md를 첫 화면에 보여 준다.
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p .github
RAW=https://raw.githubusercontent.com/zardkim/onelink/main
HUB='[`zardkim/onelink`](https://hub.docker.com/r/zardkim/onelink)'
for f in README.md README.en.md; do
  { echo "<!-- github-docs.sh가 루트의 $f 로 만든 파일입니다. 직접 고치지 마세요. -->"
    sed -e "s#https://gitea[^ ]*/docker-compose.yml#$RAW/.github/docker-compose.yml#" \
        -e "s#https://gitea[^ ]*/env.example#$RAW/env.example#" \
        -e 's#\(["(]\)assets/#\1../assets/#g' -e 's#(LICENSE)#(../LICENSE)#' \
        -e "s#^\*\*필요한 것:.*#&\n\n**도커 이미지:** $HUB (Docker Hub)#" \
        -e "s#^\*\*Requirements:.*#&\n\n**Docker image:** $HUB on Docker Hub#" "$f"
  } > ".github/$f"
done
sed 's#harbor.nurilab.pe.kr/onelink/onelink#zardkim/onelink#' docker-compose.yml > .github/docker-compose.yml
grep -q 'image: zardkim/onelink:latest' .github/docker-compose.yml
grep -q "$RAW/.github/docker-compose.yml" .github/README.md && grep -q "$RAW/.github/docker-compose.yml" .github/README.en.md
