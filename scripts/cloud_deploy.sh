#!/usr/bin/env bash
set -euo pipefail

# Safe Linux cloud deployment / update script (preserves database and resume volumes).

EXPECTED_HASH="6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452"
MODEL_FILE="models/all-MiniLM-L6-v2/model.onnx"
VOCAB_FILE="models/all-MiniLM-L6-v2/vocab.txt"
REVISION="855bcf54d21334332f75db10bdd48970ff0ef547"

if [ ! -f .env ]; then
  echo "ERROR: .env file not found. Copy .env.example to .env and configure DB credentials first." >&2
  exit 1
fi

if [ ! -f "${MODEL_FILE}" ] || [ ! -f "${VOCAB_FILE}" ]; then
  echo "Downloading pinned SBERT ONNX model and vocabulary..."
  mkdir -p models/all-MiniLM-L6-v2
  curl -fsSL -o "${MODEL_FILE}" "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/${REVISION}/onnx/model.onnx"
  curl -fsSL -o "${VOCAB_FILE}" "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/${REVISION}/vocab.txt"
fi

echo "${EXPECTED_HASH}  ${MODEL_FILE}" | sha256sum -c -

echo "Building and updating containers without removing volumes..."
docker compose -f docker-compose.yml -f deploy/docker-compose.cloud.yml build
docker compose -f docker-compose.yml -f deploy/docker-compose.cloud.yml up -d

echo "Waiting for local health check..."
for i in $(seq 1 30); do
  if curl -fsS http://127.0.0.1:8080/health >/dev/null 2>&1; then
    curl -fsS http://127.0.0.1:8080/health
    echo ""
    echo "Deployment health check passed."
    exit 0
  fi
  sleep 3
done

echo "ERROR: Application did not become healthy in time. Inspect logs with: docker compose logs -f app" >&2
exit 1
