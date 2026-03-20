#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SERVICE_NAME="tg-media-uploader.service"
TARGET_PATH="/etc/systemd/system/${SERVICE_NAME}"
WORKDIR="${WORKDIR:-${PROJECT_ROOT}}"
ENV_FILE="${ENV_FILE:-${PROJECT_ROOT}/.env}"
PYTHON_BIN="${PYTHON_BIN:-${PROJECT_ROOT}/.venv/bin/python}"

TMP_FILE="$(mktemp)"
trap 'rm -f "${TMP_FILE}"' EXIT

sed \
  -e "s|/opt/telegram-media-uploader|${WORKDIR}|g" \
  -e "s|/opt/telegram-media-uploader/.venv/bin/python|${PYTHON_BIN}|g" \
  -e "s|/opt/telegram-media-uploader/.env|${ENV_FILE}|g" \
  "${PROJECT_ROOT}/deploy/systemd/${SERVICE_NAME}" > "${TMP_FILE}"

sudo cp "${TMP_FILE}" "${TARGET_PATH}"
sudo systemctl daemon-reload
sudo systemctl enable --now "${SERVICE_NAME}"

echo "systemd 服务已安装：${TARGET_PATH}"
echo "查看日志：sudo journalctl -u ${SERVICE_NAME} -f"
