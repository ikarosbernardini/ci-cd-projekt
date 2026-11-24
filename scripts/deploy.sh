#!/usr/bin/env bash
# Simulerad driftsättning: kör imagen som en container med DEPLOY_ENV=production,
# verifierar med smoke test och rullar tillbaka till :stable om det fallerar.
# Krav: IMAGE (t.ex. ghcr.io/ägare/repo) och SHA (commit som ska driftsättas).
set -uo pipefail

: "${IMAGE:?IMAGE saknas}" "${SHA:?SHA saknas}"
NET=deploy-net
DB=deploy-db
APP=deploy-app

cleanup() { docker rm -f "$APP" "$DB" >/dev/null 2>&1; docker network rm "$NET" >/dev/null 2>&1; }
trap cleanup EXIT

start_app() { # $1 = image-tagg
  docker rm -f "$APP" >/dev/null 2>&1
  docker run -d --name "$APP" --network "$NET" -p 8000:8000 \
    -e DEPLOY_ENV=production -e DB_HOST="$DB" -e DB_USER=app \
    -e DB_PASSWORD=test-only -e DB_NAME=app "$1" >/dev/null
}

# Smoke test: svarar /health med 200 och matchar /version förväntad SHA?
smoke() { # $1 = förväntad SHA
  local i
  for i in $(seq 1 30); do
    if curl -fsS http://localhost:8000/health >/dev/null 2>&1; then
      local got
      got=$(curl -fsS http://localhost:8000/version | python3 -c 'import sys,json; print(json.load(sys.stdin)["sha"])')
      if [ "$got" = "$1" ]; then echo "Smoke test OK ($got)"; return 0; fi
      echo "Smoke test FEL: /version gav $got, väntade $1"; return 1
    fi
    sleep 1
  done
  echo "Smoke test FEL: /health svarade aldrig 200"
  docker logs "$APP" 2>&1 | tail -20
  return 1
}

docker network create "$NET" >/dev/null
docker run -d --name "$DB" --network "$NET" \
  -e MARIADB_RANDOM_ROOT_PASSWORD=1 -e MARIADB_DATABASE=app \
  -e MARIADB_USER=app -e MARIADB_PASSWORD=test-only mariadb:11 >/dev/null
for i in $(seq 1 60); do
  docker exec "$DB" healthcheck.sh --connect --innodb_initialized >/dev/null 2>&1 && break
  sleep 1
done

echo "== Driftsätter $IMAGE:$SHA =="
start_app "$IMAGE:$SHA"
if smoke "$SHA"; then
  docker tag "$IMAGE:$SHA" "$IMAGE:stable"
  docker push "$IMAGE:stable"
  echo "== Lyckad deploy, $SHA är nu stable =="
  exit 0
fi

echo "== Deploy fallerade, rullar tillbaka till stable =="
if ! docker pull "$IMAGE:stable"; then
  echo "Ingen stable finns (första deployen), ingen rollback möjlig"
  exit 1
fi
STABLE_SHA=$(docker inspect --format '{{ index .Config.Labels "org.opencontainers.image.revision" }}' "$IMAGE:stable")
start_app "$IMAGE:stable"
smoke "$STABLE_SHA" && echo "Rollback verifierad, $STABLE_SHA kör igen" || echo "Rollback FALLERADE också"
exit 1  # jobbet ska alltid bli rött när deployen fallerat
