# Telegram Media Uploader

一个面向实际部署场景整理出来的 Telegram 媒体上传项目。

这个项目专门解决这样一类需求：宿主机上持续产生视频文件，需要按规则扫描、可选转码、必要时自动分片，然后上传到 Telegram 频道或群组；同时，本地 `telegram-bot-api` 服务继续使用 Docker 独立托管，上传器本身交给宿主机 Python + `systemd` 运行。

它不是临时脚本堆叠，而是一个可以单独发布到 GitHub 的标准化项目目录。

## 项目特点

- 保留成熟运行模式：`telegram-bot-api` 用 Docker，上传器用宿主机 Python + `systemd`
- 支持按文件名日期或文件修改时间筛选上传范围
- 支持将非 MP4 文件转成 Telegram 更友好的 MP4
- 支持超大 MP4 自动分片，规避上传大小边界问题
- 支持固定标签、自动标签和 caption 模板
- 支持单次执行与 `daemon` 循环运行
- 新配置命名规范化，同时兼容旧脚本变量名
- 提供示例配置、Docker Compose、`systemd` 服务文件、安装脚本和中文文档

## 适用场景

- 直播回放自动归档到 Telegram
- 本地录播目录的无人值守上传
- B 站录播、OBS 录制文件、转存目录等的自动归档
- 需要把现有脚本整理成公开仓库的场景

## 部署架构

```text
+---------------------------+         +------------------------------+
| Host: media source dir    |         | Docker: telegram-bot-api     |
| /srv/media/input          |         | 127.0.0.1:16666             |
+-------------+-------------+         +---------------+--------------+
              |                                               ^
              v                                               |
+---------------------------+                                 |
| tg-media-uploader         |---------------------------------+
| Python package + systemd  |
| check / run-once / daemon |
+---------------------------+
```

## 项目结构

```text
telegram-media-uploader/
├── config/
│   ├── telegram-bot-api.env.example
│   └── uploader.env.example
├── deploy/
│   ├── docker/
│   │   └── docker-compose.yml
│   └── systemd/
│       └── tg-media-uploader.service
├── docs/
│   ├── plans/
│   └── wechat-article.md
├── scripts/
│   ├── install_systemd_service.sh
│   └── install_venv.sh
├── src/
│   └── tg_media_uploader/
└── tests/
```

## 环境要求

- Python 3.11 及以上
- `ffmpeg` / `ffprobe`
- Docker 与 Docker Compose
- Linux `systemd`

说明：

- 生产部署默认面向 Linux
- macOS 可以用于本地调试，但不适用 `systemd`
- Windows 如果要使用，建议自行改造为计划任务或其他守护方式

## 系统依赖安装

上传器依赖的不只是 Python，本地还需要这些系统程序：

- `python3`
- `python3 -m venv` 所需模块
- `pip`
- `ffmpeg` / `ffprobe`
- Docker
- Docker Compose

### Ubuntu / Debian

```bash
sudo apt update
sudo apt install -y python3 python3-venv python3-pip ffmpeg docker.io docker-compose-plugin
sudo systemctl enable --now docker
```

### Fedora

```bash
sudo dnf install -y python3 python3-pip ffmpeg docker docker-compose
sudo systemctl enable --now docker
```

### CentOS Stream / Rocky Linux / AlmaLinux / RHEL

这类系统通常需要先准备 `ffmpeg` 的额外仓库：

```bash
sudo dnf install -y epel-release dnf-plugins-core
sudo dnf config-manager --set-enabled crb || sudo dnf config-manager --set-enabled powertools || true
sudo dnf install -y https://mirrors.rpmfusion.org/free/el/rpmfusion-free-release-$(rpm -E %rhel).noarch.rpm
sudo dnf install -y python3 python3-pip ffmpeg docker docker-compose-plugin
sudo systemctl enable --now docker
```

### Arch Linux

```bash
sudo pacman -S --needed python python-pip ffmpeg docker docker-compose
sudo systemctl enable --now docker
```

### macOS

macOS 仅建议用于本地调试，不适合作为本文档里的 `systemd` 生产部署方式。

```bash
brew install python ffmpeg docker docker-compose
```

## Python venv 安装与使用

这个项目默认使用 `python3 -m venv` 创建独立虚拟环境。

### 手动创建虚拟环境

```bash
cd telegram-media-uploader
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
```

### 如果 `python3 -m venv` 报错

常见原因是系统里没装对应的 `venv` 模块。

- Ubuntu / Debian：安装 `python3-venv`
- Fedora：通常 `python3` 自带即可
- CentOS / Rocky / Alma / RHEL：通常 `python3` 自带即可
- Arch：安装 `python`

如果你希望直接使用仓库自带脚本，也可以执行：

```bash
./scripts/install_venv.sh
```

## 快速开始

### 1. 克隆后安装 Python 虚拟环境

```bash
cd telegram-media-uploader
./scripts/install_venv.sh
cp config/uploader.env.example .env
```

然后根据你的实际环境修改 `.env`。

### 2. 配置并启动本地 `telegram-bot-api`

```bash
cp config/telegram-bot-api.env.example config/telegram-bot-api.env
docker compose \
  -f deploy/docker/docker-compose.yml \
  --env-file config/telegram-bot-api.env \
  up -d
```

### 3. 检查配置和依赖

```bash
source .venv/bin/activate
tg-media-uploader check --env-file .env
```

### 4. 手动执行一轮上传

```bash
tg-media-uploader run-once --env-file .env
```

### 5. 安装为 `systemd` 服务

```bash
WORKDIR="$(pwd)" ENV_FILE="$(pwd)/.env" ./scripts/install_systemd_service.sh
```

安装完成后查看日志：

```bash
sudo journalctl -u tg-media-uploader.service -f
```

## 命令说明

### `check`

检查以下内容：

- 源目录是否存在
- Telegram Bot API 是否可访问
- `ffmpeg` / `ffprobe` 是否可用
- Python 虚拟环境中的依赖是否已安装

```bash
tg-media-uploader check --env-file .env
```

### `run-once`

只执行一轮扫描和上传，适合手动验证与调试。

```bash
tg-media-uploader run-once --env-file .env
```

### `daemon`

按设定间隔循环运行，适合由 `systemd` 托管。

```bash
tg-media-uploader daemon --env-file .env
```

## 核心配置项

### 上传器配置

- `UPLOADER_TELEGRAM_BOT_TOKEN`：Telegram Bot Token
- `UPLOADER_TELEGRAM_CHAT_ID`：目标频道或群组 ID
- `UPLOADER_TELEGRAM_API_BASE`：本地 `telegram-bot-api` 地址，例如 `http://127.0.0.1:16666`
- `UPLOADER_SOURCE_DIR`：待扫描的视频目录
- `UPLOADER_SCAN_SCOPE`：扫描范围，支持 `all`、`today`、`before_today`、`on_or_before_today`
- `UPLOADER_DATE_SOURCE`：日期来源，支持 `name_first`、`name_only`、`mtime`
- `UPLOADER_CONVERT_TO_MP4`：是否启用 MP4 转码
- `UPLOADER_MAX_UPLOAD_MB`：超出该大小时自动分片
- `UPLOADER_TAGS`：固定标签列表
- `UPLOADER_CAPTION_TEMPLATE`：caption 模板

### `daemon` 配置

- `UPLOADER_LOOP_INTERVAL`：循环间隔秒数
- `UPLOADER_MIN_SLEEP`：最小休眠秒数
- `UPLOADER_SLEEP_MODE`：`after_finish` 或 `fixed_start`
- `UPLOADER_LOCK_FILE`：锁文件路径
- `UPLOADER_BACKOFF_MAX`：失败时最大退避秒数

### `telegram-bot-api` 配置

- `TELEGRAM_API_ID`
- `TELEGRAM_API_HASH`
- `TELEGRAM_API_PORT`
- `TELEGRAM_API_DATA_DIR`

完整示例见：

- [config/uploader.env.example](config/uploader.env.example)
- [config/telegram-bot-api.env.example](config/telegram-bot-api.env.example)

## 兼容旧变量

为了平滑迁移，项目优先读取新的 `UPLOADER_` 配置名，但也兼容旧脚本里常见的变量名，例如：

- `TG_BOT_TOKEN`
- `TG_CHAT_ID`
- `TG_API_BASE`
- `VIDEO_DIR`
- `VIDEO_EXTS`
- `UPLOAD_SCOPE`

这意味着你可以逐步迁移，不需要一次性改完所有历史配置。

## 部署文件

仓库内已提供以下部署资产：

- Docker Compose：[deploy/docker/docker-compose.yml](deploy/docker/docker-compose.yml)
- `systemd` 服务文件：[deploy/systemd/tg-media-uploader.service](deploy/systemd/tg-media-uploader.service)
- Python 环境安装脚本：[scripts/install_venv.sh](scripts/install_venv.sh)
- `systemd` 安装脚本：[scripts/install_systemd_service.sh](scripts/install_systemd_service.sh)

## 故障排查

### `check` 失败

- 确认 `.env` 中的 `UPLOADER_SOURCE_DIR` 存在
- 确认 `UPLOADER_TELEGRAM_API_BASE` 指向可访问的本地 Bot API
- 确认 `ffmpeg` 和 `ffprobe` 在 `PATH` 中
- 确认已经执行过 `python3 -m venv .venv` 或 `./scripts/install_venv.sh`
- 确认当前已激活 `.venv`

### 上传时报 Telegram 错误

- 确认 Bot 已加入目标频道或群组
- 确认 `UPLOADER_TELEGRAM_CHAT_ID` 正确
- 先执行 `check`，排除连通性问题

### 大文件上传失败

- 保持 `UPLOADER_SPLIT_LARGE_VIDEO=true`
- 适当降低 `UPLOADER_MAX_UPLOAD_MB`
- 必要时确认本地 Bot API 是否运行正常

## 测试

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## 安全提示

- 不要把真实的 `.env` 提交到 GitHub
- 不要提交真实的 `TELEGRAM_API_ID`、`TELEGRAM_API_HASH`、Bot Token
- 如果你的旧目录中已经存在真实凭据，建议只发布这个新目录，不要直接公开父目录仓库

## 文档补充

- 设计文档：[docs/plans/2026-03-20-telegram-media-uploader-design.md](docs/plans/2026-03-20-telegram-media-uploader-design.md)
- 实现计划：[docs/plans/2026-03-20-telegram-media-uploader.md](docs/plans/2026-03-20-telegram-media-uploader.md)
- 微信公众号文稿：[docs/wechat-article.md](docs/wechat-article.md)

## 后续建议

- 补一个明确的 License
- 如果你后续需要支持更多来源平台，可以继续抽象扫描规则和命名规则
- 如果未来要加 Web 管理界面，建议单独作为上层项目，不要把当前 CLI 上传器做重
