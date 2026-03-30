#!/usr/bin/env bash
set -e

if [ -z "$SOURCE" ]; then
  echo "ERROR: SOURCE is not set. Use yandex or twogis"
  exit 1
fi

if [ -z "$CATEGORY" ]; then
  echo "ERROR: CATEGORY is not set"
  exit 1
fi

ARGS=(python -m app.main --source "$SOURCE" --category "$CATEGORY")

if [ -n "$REGION" ]; then
  ARGS+=(--region "$REGION")
fi

if [ -n "$CITY" ]; then
  ARGS+=(--city "$CITY")
fi

if [ -n "$DISTRICT" ]; then
  ARGS+=(--district "$DISTRICT")
fi

if [ -n "$MAX_ITEMS" ]; then
  ARGS+=(--max-items "$MAX_ITEMS")
fi

echo "Running: ${ARGS[*]}"

if [ "$SOURCE" = "twogis" ]; then
  export DISPLAY=:99
  Xvfb :99 -screen 0 1920x1080x24 &
  sleep 2
  exec "${ARGS[@]}"
else
  exec "${ARGS[@]}"
fi