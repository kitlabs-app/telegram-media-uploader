#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_DIR="${PROJECT_ROOT}/.venv"

if ! python3 -m venv --help >/dev/null 2>&1; then
  echo "未检测到 python3 的 venv 模块。"
  echo "Ubuntu / Debian 请先执行：sudo apt install -y python3-venv"
  exit 1
fi

python3 -m venv "${VENV_DIR}"
"${VENV_DIR}/bin/pip" install --upgrade pip
"${VENV_DIR}/bin/pip" install -e "${PROJECT_ROOT}"

echo "虚拟环境已安装：${VENV_DIR}"
echo "激活命令：source ${VENV_DIR}/bin/activate"
