# 服务器部署、无浏览器授权、迁移与续期

> 全部结论来自 2026-12-14 在 Ubuntu 24.04（WSL2，无桌面、无钥匙串）上对 0.1.15 的实测。

## 1. 授权机制（实测）

| 项目 | 事实 |
|---|---|
| 登录方式 | 设备授权。`auth login` 输出 `https://aipoju.com/device-authorize?loginId=<uuid>`，在已登录官网的浏览器里点“确认登录”后，CLI 自动完成登录 |
| 授权链接有效期 | 约 5 分钟 |
| 授权页显示 | 设备“破局 CLI · <主机名>”、系统、客户端版本；授权后会出现在官网设备管理 <https://aipoju.com/user/devices>（登录设备列表，显示系统、登录时的版本、最后活跃时间），可以随时“下线”，下线后可以“删除记录” |
| 凭据存储 | Windows：凭据管理器 `breakout-cli:access-token` / `breakout-cli:refresh-token`；macOS：钥匙串；Linux 有 Secret Service 时用 Secret Service，**否则写文件** `~/.breakout/credentials.json`（目录 700，文件 600，未加密） |
| 其他文件 | `~/.breakout/config.json`：`baseUrl`、`deviceId` |
| access token | JWT，有效期约 20 小时 |
| refresh token | JWT，有效期约 180 天，带 `token_family`/`session_id` |
| 自动刷新 | access 过期或无效时，CLI 自动用 refresh 换新，**refresh 同时轮换**，新的 180 天从刷新时刻起算 |
| 重放检测 | 旧 refresh token 再用会报 `检测到 refresh token 重放或会话已撤销，请重新登录。`（实测轮换后的新会话不受影响） |
| 会员有效期 | 与 token 无关，`account show` 的 `expireTimeShanghai`。会员到期后能力受限 |

由此推出：

- **续期 = 每隔不到 180 天至少有一次鉴权调用。** access 只有 20 小时，所以只要每天跑一次任意鉴权命令，refresh 就会每天被轮换、续满 180 天。
- **迁移 = 在新机器上重新授权**，不要复制凭据。复制过去后，两台机器谁先刷新谁有效，另一台下次刷新就会失效。
- **同一台机器上的多个进程**（cron、MCP、Agent）共享同一个凭据文件，CLI 自己负责轮换。避免在同一秒并发触发刷新（推断：存在竞态时可能让其中一个进程拿到旧 token；遇到就重新登录）。

## 2. 安装

### 一键脚本（推荐）

```bash
# 把整个 skill 目录传到服务器，例如 ~/.claude/skills/aipoju-breakout-cli 或 ~/.codex/skills/aipoju-breakout-cli
bash scripts/install_server.sh --login --keepalive                       # 有 npm 用 npm，否则装原生二进制
bash scripts/install_server.sh --method binary --mirror --login --keepalive \
     --webhook 'https://open.feishu.cn/open-apis/bot/v2/hook/xxx' --webhook-type feishu
```

### 手动：不装 Node，直接用原生二进制

npm 包只是个 Node 外壳，真正的程序是各平台子包里的 Go 静态二进制：

```bash
VER=0.1.15; PLAT=linux-x64            # 可选 linux-arm64 / darwin-arm64 / darwin-x64
REG=https://registry.npmmirror.com    # 海外服务器用 https://registry.npmjs.org
curl -fsSL "$REG/@aipoju/breakout-cli-$PLAT/-/breakout-cli-$PLAT-$VER.tgz" | tar -xz -C /tmp
install -m 755 /tmp/package/bin/breakout ~/.local/bin/breakout
ln -sf ~/.local/bin/breakout ~/.local/bin/breakout-cli
breakout version
```

查最新版本：`curl -s $REG/@aipoju/breakout-cli/latest | grep -o '"version":"[^"]*"'`。这种装法以后用 `breakout update` 自升级。

### 手动：npm

```bash
npm install -g @aipoju/breakout-cli@latest --registry https://registry.npmmirror.com
```

## 3. 无浏览器授权

```bash
env -u DBUS_SESSION_BUS_ADDRESS breakout auth login --no-browser
# 输出：请在浏览器完成官网授权：https://aipoju.com/device-authorize?loginId=...
# 在手机或电脑上（已登录 aipoju.com）打开链接 → 确认登录 → 服务器端自动显示“登录成功”
# 文件后端会额外提示：登录凭据以未加密文件保存于 ~/.breakout/credentials.json（目录权限 700，文件权限 600）
```

Agent 代办时：后台启动这条命令，读出链接发给用户，等用户确认后再查 `auth status`。用户也可以把链接转发给自己的手机。

为什么要 `env -u DBUS_SESSION_BUS_ADDRESS`：有些服务器装了桌面组件，SSH 登录时带有 D-Bus 会话，CLI 会把凭据写进 Secret Service；而 cron 和 systemd 没有这个会话，读不到凭据，于是表现为“莫名其妙未登录”。统一去掉这个变量就能固定走文件后端。（依据 go-keyring 的实现逻辑推断；纯无桌面服务器本来就会走文件后端。）

## 4. 续期保活

### cron（install_server.sh --keepalive 自动写入）

```cron
23 9,21 * * * PATH=$HOME/.local/bin:/usr/local/bin:/usr/bin:/bin env -u DBUS_SESSION_BUS_ADDRESS python3 /path/to/aipoju-breakout-cli/scripts/bk_doctor.py --keepalive --quiet --no-update-check --webhook 'URL' --webhook-type feishu >> $HOME/.breakout/keepalive.log 2>&1 # breakout-keepalive
```

`bk_doctor.py --keepalive` 会调用一次 `account show`（access 过期时触发轮换），然后检查：

- 退出码 2（会话失效/未登录）→ 推送“请重新 `auth login --no-browser`”
- refresh 剩余天数或会员剩余天数低于 `--warn-days`（默认 14）→ 推送告警，退出码 4
- 正常时在 `--quiet` 模式下不输出

### systemd timer（不用 cron 时）

```ini
# ~/.config/systemd/user/breakout-keepalive.service
[Unit]
Description=breakout token keepalive
[Service]
Type=oneshot
Environment=PATH=%h/.local/bin:/usr/local/bin:/usr/bin:/bin
UnsetEnvironment=DBUS_SESSION_BUS_ADDRESS
ExecStart=/usr/bin/python3 %h/.claude/skills/aipoju-breakout-cli/scripts/bk_doctor.py --keepalive --quiet --no-update-check

# ~/.config/systemd/user/breakout-keepalive.timer
[Unit]
Description=breakout keepalive twice daily
[Timer]
OnCalendar=*-*-* 09,21:23:00
Persistent=true
[Install]
WantedBy=timers.target
```

```bash
systemctl --user daemon-reload && systemctl --user enable --now breakout-keepalive.timer
loginctl enable-linger "$USER"     # 用户没登录时也执行
```

### Windows 服务器

凭据在当前用户的凭据管理器里。计划任务必须以**同一个用户**身份运行：

```powershell
$a = New-ScheduledTaskAction -Execute "python" -Argument "C:\path\aipoju-breakout-cli\scripts\bk_doctor.py --keepalive --quiet --no-update-check"
$t = New-ScheduledTaskTrigger -Daily -At 9:23am
Register-ScheduledTask -TaskName "breakout-keepalive" -Action $a -Trigger $t -User $env:USERNAME
```

## 5. Docker

```dockerfile
FROM debian:bookworm-slim
ARG VER=0.1.15
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates python3 && rm -rf /var/lib/apt/lists/* \
 && curl -fsSL https://registry.npmjs.org/@aipoju/breakout-cli-linux-x64/-/breakout-cli-linux-x64-${VER}.tgz | tar -xz -C /tmp \
 && install -m 755 /tmp/package/bin/breakout /usr/local/bin/breakout && rm -rf /tmp/package
COPY aipoju-breakout-cli /opt/aipoju-breakout-cli
VOLUME /root/.breakout
```

```bash
docker run -it --rm -v breakout-cred:/root/.breakout img breakout auth login --no-browser   # 首次授权
docker run --rm -v breakout-cred:/root/.breakout img breakout account show --json
```

凭据放在命名卷里，容器重建不会丢。**不要**把同一个卷同时挂到多个并行运行的容器上做刷新（同 P1）。

## 6. 多机与迁移清单

1. 新机器：安装 → `auth login --no-browser` → `bk_doctor.py` 返回 0 → 配置保活。
2. 旧机器不再用时：`breakout auth logout`，或在 <https://aipoju.com/user/devices> 下线“破局 CLI · <主机名>”。
3. 每台机器在官网是独立设备，可以单独下线，互不影响（实测：下线 Linux 测试机后，同名的 Windows 设备仍然正常）。主机名相同时，按“系统 + 最后活跃时间”区分。
4. 设备列表里的“最后活跃”时间可以用来判断某台服务器的保活是否在正常运行。
5. 备份：凭据不需要备份，丢了就重新授权（30 秒的事）。需要备份的只有 `config.json`（如果改过 endpoint）。

## 7. 安全

- `credentials.json` 是明文 JWT，权限必须保持 600，不要提交到 Git 或打进镜像层（用卷挂载）。
- 怀疑泄露：在 <https://aipoju.com/user/devices> 下线该设备，或在本机 `auth logout`。refresh 轮换加重放检测会让被盗的旧 token 失效。
- `doctor --export` 生成的是脱敏诊断包，可以发给官方排障；不要发送 `~/.breakout` 目录本身。
