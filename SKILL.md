---
name: aipoju-breakout-cli
description: 破局CLI助手——用破局CLI（breakout 命令）一站式查询和操作 AI破局俱乐部官网（aipoju.com）。能查账号与会员有效期，搜主题（精华、热门、分类、按作者，含洋哥/findyi/易洋），点赞、收藏、评论、投币，查破局行动和行动营（训练营）、行动手册和预习手册、线下组局、Skill 商城与发布、AI 之心、勋章，和 AI 洋哥（Yangclaw）对话；还负责破局CLI的安装、登录授权、服务器无浏览器部署、换机迁移和授权自动续期。用户提到破局CLI、破局官网、AI破局俱乐部、洋哥、行动营、组局、AI 之心、breakout 时使用。
---

# 破局CLI助手（v2，基准 breakout 0.1.15）

`breakout` 与 `breakout-cli` 是同一个程序。所有命令都支持 `--json`。本 Skill 的规则全部来自 0.1.15 实机 `--help`、`capabilities describe`、CLI 内置官方 Skill 和实测（2026-12-14）。

## 1. 第一步：自检

```bash
python scripts/bk_doctor.py            # 0 就绪 / 1 无 CLI / 2 未登录或会话失效 / 3 错误 / 4 告警
```

- **未安装**：桌面 `npm install -g @aipoju/breakout-cli@latest`；服务器 `bash scripts/install_server.sh --login --keepalive`（无 Node 也可，见 `references/server-deploy.md`）。
- **未登录**：有浏览器 → `breakout auth login`；服务器/SSH/容器 → `breakout auth login --no-browser`，把输出的链接发给用户，在任意已登录官网的设备上点“确认登录”（约 5 分钟有效），命令会自动完成。
- **会话失效（“refresh token 重放或会话已撤销”）**：在本机重新登录。原因通常是同一份凭据被复制到了别的机器。
- 运行在破局 Agent 内（存在 `BREAKOUT_DESKTOP_BRIDGE_URL`）时 CLI 共享桌面登录，**不要**发起第二次登录。
- 永远不要读取、打印或外传 token（`~/.breakout/credentials.json`、系统钥匙串）。

## 2. 调用方式

优先用 `scripts/bk.py`：自动加 `--json`、归一错误、规整各命令不一致的返回结构、翻页、按日期过滤。

```bash
python scripts/bk.py [--fields a,b.c] [--limit N] [--max-chars N] [--pages N] [--days N | --since D --until D] -- <breakout 参数>
```

返回 `{"ok":true,"meta":{...},"context":{websiteUrl,...},"records":[...]}`，对象型结果用 `data`（`context` 默认省略长策略文本，规则见第 4 节；需要原文加 `--full-context`；`--raw` 原样透传），失败为 `{"ok":false,"error":{...},"hint":"..."}`。退出码：2 是鉴权问题，3 是限流，4 是参数问题。直接调 `breakout ... --json` 也可以，返回结构见 `references/output-shapes.md`。

## 3. 意图 → 命令路由（先用固定命令，覆盖不到再用 `call`）

| 用户意图 | 命令 |
|---|---|
| 我的账号 / 会员有效期 | `account show` |
| 洋哥 / findyi / 易洋 最近发了什么 | `topic author --user-number 1 --size 20`（三个别名是同一人，编号 1） |
| 某作者的主题 | `topic author --user-number <编号>`；只知道昵称时用 `--nickname <精确昵称>`，重名时向用户要编号 |
| 我发的帖子 | `topic mine`（不要用昵称去推断当前用户） |
| 关键词搜主题 | `topic list -k <词> --size 20` |
| 精华 / 热门 | `topic list --elite`、`topic list --hot`（热门翻页回传 `--snapshot`；bk.py `--pages` 自动处理） |
| 按分类 / 人群 / 星球标签 | 先 `topic categories`，再 `topic list --category <ID或完整名称>`；`--audience 1-4`；`--tag-id` |
| 主题详情 / 评论 / 回复 | `topic detail <topicId>`、`topic comments <topicId>`、`topic replies <commentId>` |
| 我的收藏 / 收藏历史 | `topic collections`（当前仍在收藏的）/ `topic collection-history`（含已移除的） |
| 点赞 / 收藏 / 评论 / 投币 | 见第 4 节写入规则 |
| 近期行动营（含“训练营”说法） | `action list`；最新一期破局行动 `action latest`；行动批次 `action action-list`（仅在用户明确问批次时） |
| 我参加过的行动营 | `action mine`（不要逐个 camp 探测） |
| 行动手册 / 预习手册 | 先看 `capabilities --json` 里 `action.query` 是否开放 `camp_manual` / `camp_preview_manual`，再 `action manual <行动营ID>` / `action preview-manual <ID>`（`--limit ≤50000`，按 `--offset` 续读） |
| 某地组局 | `group list --city 北京 --status 报名中`（地点必须放 `--province/--city/--district`，不要塞进 `-k`） |
| 我参加 / 我发起的组局 | `group joined` / `group mine`（不要拿 `group history` 查自己） |
| 某人的组局足迹 | `group history <星球编号>`（只能传编号，不支持分页） |
| AI 之心 | `heart balance`/`ledger`/`ranking`/`statistics`。字段固定叫法：`aiHeart`/`heart`=AI 之心、`heartChip`=心片、`heartLite`=晶体 |
| 勋章 | `medal list`/`catalog`/`stats`/`detail <ID>` |
| Skill 商城 | `skill catalog -k <词>`、`skill library`（已安装）、`skill submissions`（我发布的）、`skill role` |
| 问 AI 洋哥 / Yangclaw | `yangclaw ask "<问题>" --json [--session <session_id>]`；历史 `yangclaw sessions` → `yangclaw history <session_id>`；首页预置问题 `yangclaw presets` |
| 人物别名解析 | `person resolve <别名>`（位置参数） |
| 能力清单 / 动态调用 | `capabilities --json`、`capabilities describe <能力ID>`、`call <能力ID> --set k=v` |
| 排障 | `python scripts/bk_doctor.py`，再 `breakout doctor --json`，必要时 `doctor --export <目录>` |

跨模块问题就分别调用再合并。通常一次精准查询就够，不要同义词扇出几十次调用。完整参数见 `references/commands.md`。

## 4. 硬规则（官方策略 + 实测）

1. **只读默认**：查询类直接执行。写操作（like/unlike、collect/uncollect、comment、comment-delete、comment-like、coin、skill install/publish/update/rename/logo/images、yangclaw ask/new、config set-endpoint、integrate、update）先向用户说明将要做什么并取得同意。
2. **投币不可撤销**：确认主题和数量（1–3，同一主题累计最多 3 枚，不能给自己投）后再执行 `topic coin <topicId> --amount N --request-id <16-64位> --yes`。超时或结果未知时，先 `topic coin-status`，重试必须复用**同一个** request-id、主题和数量。换号就是再扣一次。花的是破局币，不是 AI 之心。
3. **链接**：结果或 `_context` 里有 `websiteUrl` 就必须保留为可点击的 Markdown 链接（记录级链接挂在标题上）。没有就不要编造路由，也不要换成知识星球链接。
4. **报名**：行动营和组局只给返回的详情页链接，让用户自己去报名。不构造报名地址，CLI 也没有报名、打卡、创建功能。
5. **组局费用**：CLI 故意不返回预估费用。不得根据 price、押金、餐费等字段推算或描述“预估费用”；用户问到某个明确的实际收费字段时才如实报告。
6. **Yangclaw 原文**：展示 `ask` 的 answer 或 `history` 里 assistant 的 content 时，完整逐字展示，保留段落、列表、链接和追问。只有用户要求时才做摘要，并标明“摘要”。自己的补充要和原文分开。`--jsonl` 流式输出以最终 `result.answer` 为准，不要再拼接 delta。中断后用 `history` 核对，不要换 request-id 重发。
7. **行动营命名**：用户说“训练营”按“行动营”处理，回答里统一叫“行动营”。命令和字段名（camp/campId）保持原样。
8. **ID**：topic 系列只用列表返回的数字 `topicId`（字符串形式）。评论、组局、行动营、勋章用 UUID。Yangclaw 会话用 `session_id`。回复评论时，parent 必须属于同一主题。
9. **时间**：0.1.15 已把主题和评论时间统一为带 `+08:00` 的上海时间，并附带 `*EpochMs`；其他模块用 `*Shanghai` 字段。直接展示，**不要再加减 8 小时**（旧版“差 8 小时”的说法已失效）。
10. **收藏口径**：分别报告“当前仍收藏 N 个”和“曾收藏现已移除 M 个”，逐条保留 `collectionStatus`，不要把已移除的说成还在收藏。
11. **同步延迟**：主题每小时从知识星球同步一次，最新内容可能晚约 60 分钟。查不到最新帖时要说明这一点。
12. **权限**：能力在后台关闭或账号无权限时如实告知，不要绕过，也不要冒用他人身份。精华评审（`topic_review.*`）只有评审人可用。
13. **不要**用 `topic mutate`/`toggle_like` 等原始写入代替固定命令；不要为只读请求调用 `mutate`。

## 5. 动态能力（`call` / MCP）

15 项能力：`account.query`、`topic.query`、`topic.mutate`、`action.query`、`group.query`、`skill_store.query`、`skill_store.mutate`、`ai_heart.query`、`medal.query`、`yangclaw.query`、`yangclaw.chat`、`topic_review.me`、`topic_review.unreviewed_pool`、`topic_review.review_history`、`topic_review.score_consensus`。

- 先 `capabilities describe <ID>` 看 operation 枚举，INVALID_INPUT 的报错信息本身就是文档。
- `--set` 会自动把值转成整数和布尔（`--set pageSize=5 --set elite=true`），并覆盖 `--input`/`--input-file` 中的同名字段。
- MCP：`breakout mcp serve`（stdio）暴露 15 个工具 `breakout_<能力ID>`。配置方法见 `references/capabilities.md`。

## 6. 服务器 / 迁移 / 续期（要点）

- 凭据存储：Windows 存在凭据管理器，macOS 存在钥匙串，**无钥匙串的 Linux 自动落盘** `~/.breakout/credentials.json`（目录 700，文件 600）。
- 生命周期：access token 约 20 小时；refresh token 约 180 天，**每次刷新都会轮换并重新计 180 天**。只要每隔不到 180 天有一次鉴权调用，就会一直续期（会员到期除外）。
- **一机一份凭据**：旧 refresh token 被再次使用会触发重放检测，返回“请重新登录”。迁移到新机器时，在新机器上执行 `auth login --no-browser`，不要复制凭据文件。
- 保活：`bash scripts/install_server.sh --keepalive [--webhook URL]` 写入每天 2 次的 cron，运行 `bk_doctor.py --keepalive`，失败或快到期时推送飞书/企业微信/钉钉。
- 完整步骤（systemd timer、Docker、多机、下线设备）：`references/server-deploy.md`。

## 7. 参考文件（按需加载）

| 文件 | 内容 |
|---|---|
| `references/commands.md` | 0.1.15 全部命令与参数 |
| `references/capabilities.md` | 15 项能力的 operation 枚举、`call` 示例、MCP 配置 |
| `references/output-shapes.md` | 各命令返回结构、关键字段、空结果形态 |
| `references/pitfalls.md` | 实测陷阱，以及 0.1.6 时代已失效的旧结论 |
| `references/workflows.md` | 常用场景 SOP（日报、找组局、手册学习计划、Yangclaw、投币、发布/更新 Skill） |
| `references/server-deploy.md` | 服务器安装、无浏览器授权、凭据迁移、续期保活、Docker |

CLI 升级后：先跑 `bk_doctor.py`，再用 `breakout <cmd> --help` 和 `capabilities --json` 对照本 Skill。有出入时以 CLI 实际输出为准，并更新 references。
