# 破局CLI助手（aipoju-breakout-cli）

AI 破局俱乐部官网 CLI（[breakout](https://aipoju.com/cli)，`@aipoju/breakout-cli` 0.1.15）的 Agent Skill。适用于 Claude Code、Codex、Cursor、WorkBuddy 等能读取 `SKILL.md` 的 Agent。

## 目录

```
SKILL.md                    # 主指令：自检、意图路由、硬规则
scripts/bk.py               # 统一调用器：错误归一、结构规整、翻页、日期过滤
scripts/bk_doctor.py        # 自检、凭据健康度、--keepalive 续期、webhook 告警
scripts/install_server.sh   # Linux/macOS：安装（npm 或原生二进制）、无浏览器授权、保活 cron
references/                 # commands / capabilities / output-shapes / pitfalls / workflows / server-deploy
```

## 安装 Skill

```bash
# 桌面（以 Cursor 和 Claude Code 为例）
cp -r aipoju-breakout-cli ~/.cursor/skills/aipoju-breakout-cli
cp -r aipoju-breakout-cli ~/.claude/skills/aipoju-breakout-cli

# 服务器
scp -r aipoju-breakout-cli server:~/.claude/skills/aipoju-breakout-cli
ssh server 'bash ~/.claude/skills/aipoju-breakout-cli/scripts/install_server.sh --mirror --login --keepalive'
```

脚本只依赖 Python 3.8+ 标准库和 bash/curl/tar。

## 授权与续期（一句话版）

每台机器各自执行 `breakout auth login --no-browser`，在手机上打开链接确认；之后每天跑一次 `bk_doctor.py --keepalive`，refresh token 就会不断续满 180 天。不要在机器之间复制凭据。详见 `references/server-deploy.md`。
