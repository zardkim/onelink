# 화면은 CPU 종류와 관계없으므로 빌드하는 장비에서 한 번만 만든다.
FROM --platform=$BUILDPLATFORM node:24-slim AS web
WORKDIR /web
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
COPY apps/apps.json /apps/
RUN npm run check && npm run build

FROM python:3.12-slim
WORKDIR /app
COPY backend/requirements.txt ./
# 컴파일러가 없으므로 모든 CPU용 배포 파일(wheel)이 있는 패키지만 설치된다.
RUN pip install --no-cache-dir --only-binary=:all: -r requirements.txt
COPY backend/app ./app
COPY backend/migrations ./migrations
COPY extension ./extension
COPY LICENSE apps/apps.json ./
COPY --from=web /web/dist ./static
COPY docker-entrypoint.sh /usr/local/bin/
ARG VERSION=dev
ENV APP_VERSION=$VERSION DATA_DIR=/data STATIC_DIR=/app/static EXTENSION_DIR=/app/extension LICENSE_FILE=/app/LICENSE APPS_FILE=/app/apps.json PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
VOLUME /data
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --start-interval=2s \
  CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/healthz', timeout=4)"]
ENTRYPOINT ["docker-entrypoint.sh"]
# 예약 작업과 잠금이 프로세스 하나를 전제로 하므로 --workers를 늘리지 않는다.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--no-proxy-headers", "--no-server-header", "--no-access-log"]
