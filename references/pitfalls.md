# 陷阱清单（breakout 0.1.15 实测）

## 当前有效

| # | 陷阱 | 证据 | 规避 |
|---|---|---|---|
| P1 | 同一份凭据多机共用会互相踢掉 | 刷新后旧 refresh token 再用：`检测到 refresh token 重放或会话已撤销，请重新登录。` | 一机一登录：`auth login --no-browser`。不要复制 `credentials.json` |
| P2 | Linux 下 login 和 cron 用的凭据后端不一致 | go-keyring：有 D-Bus 会话时写进 Secret Service，没有时写文件。cron 环境通常没有 D-Bus | login、cron、MCP 统一用 `env -u DBUS_SESSION_BUS_ADDRESS`，固定走文件后端（推断，按实现逻辑） |
| P3 | 未登录错误不是 JSON | 即使加了 `--json`，stderr 也是纯文本 `错误：尚未登录…`，退出码 1 | 判断看退出码和 stderr 文本（`bk.py` 已处理） |
| P4 | 业务错误输出在 stderr | `{"error":{"code":"INVALID_INPUT",...},"ok":false}`，stdout 为空 | 解析错误时要读 stderr |
| P5 | 未知子命令不报错 | `breakout topic foo` 打印帮助，退出码 0 | 脚本里不能用退出码判断命令是否存在，看 stdout 是否为 JSON |
| P6 | `action mine` 为空时没有 `records` | 只返回 `{total:0,pageNum,pageSize}` | 用 `.get("records", [])` |
| P7 | 返回结构因命令而异 | `topic author` 在 `topics.records`；comments 和 yangclaw sessions 用 Spring 分页的 `content`；heart ranking/statistics、medal catalog、skill library 是裸数组 | 用 `bk.py` 或参照 output-shapes.md |
| P8 | 评论正文字段是 `commentContent` | `content` 是列表本身的键名 | 取 `content[i].commentContent` |
| P9 | Yangclaw 字段是 snake_case | `session_id`、`created_atShanghai` | history/ask 用 `session_id` |
| P10 | 主题 `title` 经常为空 | 洋哥的帖子大多没有标题 | 截取 `content` 前 30–50 字当标题 |
| P11 | topicId 必须用列表返回的数字 ID | `topic detail 999` → `主题不存在，请使用官网主题列表返回的 topicId（数字ID）` | 不要用 `url` 里的知识星球 ID |
| P12 | 组局地区是行政区划代码 | `province:"12", city:"1201"` | 筛选时可以直接传中文名；展示前把代码转成地名，状态用 `statusText` |
| P13 | `group list -k` 只搜标题和组局官 | 官方 Skill 明确说明 | 地点放 `--province/--city/--district` |
| P14 | `group history` 没有分页参数 | `--help` 里没有 page/size | 只传编号；用 `hasMore`/`totalCount` 判断 |
| P15 | `action list` 的生命周期要看 `effectiveStatusLabel` | `statusLabel=启用` 只表示后台启停 | 判断是否“报名中/进行中”看 `effectiveStatusLabel` 或时间区间 |
| P16 | 手册默认关闭 | 能力清单不包含 `camp_manual` 时调用会被拒 | 先查 `capabilities`，没开放就如实告知 |
| P17 | 热门翻页依赖 snapshot | `--hot` 返回 `snapshot` 和 `reset` | 下一页带上 `--snapshot`；`reset=true` 时从返回的页码重新开始 |
| P18 | 投币重试换号 = 重复扣币 | 官方说明 | 复用 request-id，先查 `coin-status` |
| P19 | 主题同步延迟约 60 分钟 | `_context.topicSync` | 查不到最新帖时说明延迟 |
| P20 | `update` 只更新“独立安装” | `--help`：检查并更新独立安装的破局官网 CLI | npm 安装的用 `npm i -g @aipoju/breakout-cli@latest` |
| P21 | PowerShell 5.1 会吃掉原生命令参数里的双引号 | 通用问题 | `--input` 改用 `--input-file`；中文参数可以正常传 |
| P22 | Windows 下 Write 工具和 Git 可能把 `.sh` 写成 CRLF | 服务器上报 `set: pipefail: invalid option` | 仓库已加 `.gitattributes eol=lf`；上传前执行 `sed -i 's/\r$//' *.sh` |
| P23 | 设备授权链接约 5 分钟过期 | 授权页显示倒计时 4:44 | 过期就重新执行 `auth login --no-browser` |

## 0.1.6 时代的旧结论（已失效，不要再用）

| 旧编号 | 旧说法 | 0.1.15 实际 |
|---|---|---|
| T1 | 列表时间比写入接口早 8 小时，以写入接口为准 | CLI 已统一为 `+08:00` 并附 `*EpochMs`，官方要求不得再加减 8 小时 |
| T2 | 评论字段是 `content` 数组 | 列表键是 `content`，但正文字段是 `commentContent` |
| T10 | 如实返回 advisoryFee 等费用字段 | 组局不再返回预估费用；`costPolicy` 禁止推算 |
| T12/T19 | skill 商城 207 个 | 约 381 个（会持续变化，不要写死数字） |
| T17 | `skill query` 枚举含 `logo_presets` | 仍是 15 种，但 `logo_presets` 已被 `images` 取代 |
| — | 能力 `skill.query`/`heart.query`/`person.query` | 改名为 `skill_store.*`、`ai_heart.query`；`person` 是本地命令 |
| — | 能力共 14 条 | 15 条（新增 yangclaw、topic_review） |
| T20 | `parse_output.py --field` 语义问题 | 旧脚本已被 `bk.py --fields` 取代 |
| check_env | 用 WorkBuddy 托管 Node 路径兜底 | 新脚本按 `BREAKOUT_BIN` → PATH → `~/.local/bin` 的顺序查找 |
