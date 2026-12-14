#!/usr/bin/env bash
# install_server.sh — 在 Linux/macOS 服务器上安装 breakout CLI、无浏览器授权、配置续期保活
#
# 用法：
#   bash install_server.sh                         # 自动选择：有 npm 用 npm，否则直接下载原生二进制
#   bash install_server.sh --method binary         # 不依赖 Node，直接装 Go 原生二进制到 ~/.local/bin
#   bash install_server.sh --mirror                # 使用 npmmirror 国内镜像下载
#   bash install_server.sh --login                 # 安装后发起 auth login --no-browser
#   bash install_server.sh --keepalive             # 安装每日保活 cron（触发 token 自动轮换）
#   bash install_server.sh --keepalive --webhook URL --webhook-type feishu
#   bash install_server.sh --version 0.1.15 --prefix /usr/local/bin
#
# 说明：
#   - 无 D-Bus 钥匙串时 CLI 自动把凭据写入 ~/.breakout/credentials.json（700/600）。
#     脚本对 login 与 cron 统一 unset DBUS_SESSION_BUS_ADDRESS，保证两者使用同一个文件后端。
#   - 一台机器一份凭据。不要把 credentials.json 复制到多台机器共用（refresh token 轮换 + 重放检测）。
set -euo pipefail

METHOD=auto
VERSION=latest
PREFIX="${HOME}/.local/bin"
REGISTRY="https://registry.npmjs.org"
DO_LOGIN=0
DO_KEEPALIVE=0
WEBHOOK=""
WEBHOOK_TYPE=feishu
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --method) METHOD="$2"; shift 2 ;;
    --version) VERSION="$2"; shift 2 ;;
    --prefix) PREFIX="$2"; shift 2 ;;
    --mirror) REGISTRY="https://registry.npmmirror.com"; shift ;;
    --registry) REGISTRY="$2"; shift 2 ;;
    --login) DO_LOGIN=1; shift ;;
    --keepalive) DO_KEEPALIVE=1; shift ;;
    --webhook) WEBHOOK="$2"; shift 2 ;;
    --webhook-type) WEBHOOK_TYPE="$2"; shift 2 ;;
    -h|--help) sed -n '2,18p' "$0"; exit 0 ;;
    *) echo "未知参数：$1" >&2; exit 2 ;;
  esac
done

log() { printf '\033[1;34m[breakout]\033[0m %s\n' "$*"; }
die() { printf '\033[1;31m[breakout]\033[0m %s\n' "$*" >&2; exit 1; }

detect_platform() {
  local os arch
  case "$(uname -s)" in
    Linux) os=linux ;;
    Darwin) os=darwin ;;
    *) die "不支持的系统：$(uname -s)" ;;
  esac
  case "$(uname -m)" in
    x86_64|amd64) arch=x64 ;;
    aarch64|arm64) arch=arm64 ;;
    *) die "不支持的架构：$(uname -m)" ;;
  esac
  echo "${os}-${arch}"
}

resolve_version() {
  if [[ "$VERSION" != "latest" ]]; then echo "$VERSION"; return; fi
  curl -fsSL "${REGISTRY}/@aipoju/breakout-cli/latest" | sed -n 's/.*"version":"\([^"]*\)".*/\1/p' | head -1
}

install_binary() {
  command -v curl >/dev/null || die "需要 curl"
  command -v tar >/dev/null || die "需要 tar"
  local plat ver url tmp
  plat="$(detect_platform)"
  ver="$(resolve_version)"
  [[ -n "$ver" ]] || die "无法获取最新版本号，可用 --version 指定或 --mirror 切换镜像"
  url="${REGISTRY}/@aipoju/breakout-cli-${plat}/-/breakout-cli-${plat}-${ver}.tgz"
  tmp="$(mktemp -d)"
  log "下载 ${url}"
  curl -fsSL "$url" -o "$tmp/pkg.tgz" || die "下载失败，试试 --mirror"
  tar -xzf "$tmp/pkg.tgz" -C "$tmp"
  mkdir -p "$PREFIX"
  install -m 0755 "$tmp/package/bin/breakout" "$PREFIX/breakout"
  ln -sf "$PREFIX/breakout" "$PREFIX/breakout-cli"
  rm -rf "$tmp"
  case ":$PATH:" in
    *":$PREFIX:"*) ;;
    *) log "把 $PREFIX 加入 PATH：echo 'export PATH=\"$PREFIX:\$PATH\"' >> ~/.bashrc"; export PATH="$PREFIX:$PATH" ;;
  esac
}

install_npm() {
  local spec="@aipoju/breakout-cli@${VERSION}"
  log "npm install -g ${spec}（registry=${REGISTRY}）"
  npm install -g "$spec" --registry "$REGISTRY"
}

if [[ "$METHOD" == "auto" ]]; then
  if command -v npm >/dev/null 2>&1; then METHOD=npm; else METHOD=binary; fi
fi
case "$METHOD" in
  npm) install_npm ;;
  binary) install_binary ;;
  *) die "--method 只能是 auto|npm|binary" ;;
esac

BIN="$(command -v breakout || true)"
[[ -n "$BIN" ]] || die "安装后仍找不到 breakout，检查 PATH"
log "已安装：$BIN（$("$BIN" version)）"

if [[ "$DO_LOGIN" == 1 ]]; then
  if env -u DBUS_SESSION_BUS_ADDRESS "$BIN" auth status >/dev/null 2>&1; then
    log "已登录，跳过 login"
  else
    log "发起无浏览器授权：在任意已登录破局官网的设备上打开下面的链接并点「确认登录」（约 5 分钟内有效）"
    env -u DBUS_SESSION_BUS_ADDRESS "$BIN" auth login --no-browser
  fi
fi

if [[ "$DO_KEEPALIVE" == 1 ]]; then
  command -v python3 >/dev/null || die "保活需要 python3"
  command -v crontab >/dev/null || die "未找到 crontab；可改用 references/server-deploy.md 里的 systemd timer"
  mkdir -p "${HOME}/.breakout"
  WH=""
  [[ -n "$WEBHOOK" ]] && WH=" --webhook '${WEBHOOK}' --webhook-type ${WEBHOOK_TYPE}"
  MIN=$(( RANDOM % 60 ))
  LINE="${MIN} 9,21 * * * PATH=${PREFIX}:/usr/local/bin:/usr/bin:/bin env -u DBUS_SESSION_BUS_ADDRESS python3 '${SKILL_DIR}/scripts/bk_doctor.py' --keepalive --quiet --no-update-check${WH} >> '${HOME}/.breakout/keepalive.log' 2>&1 # breakout-keepalive"
  ( crontab -l 2>/dev/null | grep -v '# breakout-keepalive' || true; echo "$LINE" ) | crontab -
  log "已写入 cron（每天 2 次）：$LINE"
fi

log "自检："
env -u DBUS_SESSION_BUS_ADDRESS python3 "${SKILL_DIR}/scripts/bk_doctor.py" --no-update-check || true
