# 动态能力、`call` 与 MCP（0.1.15）

> 来源：`breakout capabilities --json` 和逐项 `capabilities describe`（2026-12-14，普通用户账号）。
> 能力清单按账号角色动态下发，以实时返回为准。

## 能力总表

| 能力 ID | risk | operation 枚举 / 主要参数 |
|---|---|---|
| `account.query` | low | `profile` |
| `topic.query` | low | `list mine author detail like_stats like_records my_likes comments replies my_comments collections collection_status collection_folders categories coin_status`；参数 `keyword pageNum pageSize(≤100) snapshot elite hot category orders filters{keyword,isElite,tagId,audienceCategory} userNumber nickname topicId scope(current\|history)` |
| `topic.mutate` | medium | `toggle_like collect uncollect comment_create comment_delete comment_like coin`；coin 必须提供 `topicId amount requestId(^[a-zA-Z0-9_-]{16,64}$) confirm=true` |
| `action.query` | low | `list mine action_list latest latest_by_identity time camps camp_detail camp_manual camp_preview_manual camp_status camp_role coaches` |
| `group.query` | low | `list detail mine joined history city_summary featured_cities ranking featured` |
| `skill_store.query` | low | `catalog discovery popular monthly_popular weekly_new detail images categories library comments owned_visibility submissions submission review_mode audience_users` |
| `skill_store.mutate` | medium | `install record_usage like request_logo_upload update_logo update_name submission_create submission_create_update submission_update submission_upload_url submission_submit submission_delete comment_create report images_upload_url images_complete images_order images_delete(仅管理员)`；`visibility PUBLIC(默认)\|PRIVATE\|ORGANIZATION` |
| `ai_heart.query` | low | `ledger balance ranking statistics` |
| `medal.query` | low | `mine catalog stats detail` |
| `yangclaw.query` | low | `presets sessions history`（history 需要 `sessionId`；`page`、`size ≤100`） |
| `yangclaw.chat` | medium | `new ask stop`；`requestId` 必填；ask 需要 `question`，可选 `sessionId` |
| `topic_review.me` | medium | 无参数，读取评审人身份 |
| `topic_review.unreviewed_pool` | medium | `keyword topicId userNumber fullName xqTagIds customTagIds createdAtStart/End(ms) isElite isBid finalRating knowledgeUploaded pageNum pageSize(≤100) sortBy(createdAt\|likeCount\|comments) sortDirection` |
| `topic_review.review_history` | medium | `pageNum pageSize score(0\|1)` |
| `topic_review.score_consensus` | medium | `topicIds[](1-100) includeRequesterReview` |

0.1.6 → 0.1.15 的变化：`skill.*` 改名为 `skill_store.*`，`heart.query` 改名为 `ai_heart.query`；新增 `yangclaw.*`、`topic_review.*`、`topic.mutate coin`、`topic.query categories/coin_status`、`action.query camp_preview_manual`、`skill_store images_*`。旧版里的 `person.query` 已不在能力清单中（`person resolve` 是 CLI 本地命令）。

## `call` 用法

```bash
breakout capabilities describe topic.query --json          # 先看 Schema
breakout call topic.query --set operation=list --set keyword=Claude --set pageSize=5 --json
breakout call topic.query --set operation=list --set elite=true --set hot=true --json
breakout call topic.query --set operation=collections --set scope=history --json
breakout call group.query --set operation=city_summary --json
breakout call action.query --set operation=coaches --json
breakout call topic.query --input '{"operation":"list","filters":{"audienceCategory":2}}' --json
```

- `--set` 会把 `5` 转成整数、`true/false` 转成布尔；嵌套对象和数组用 `--input` 或 `--input-file`。
- 优先级：`--set` > `--input`/`--input-file`。
- PowerShell 里传 `--input` JSON 时引号容易被吃掉，改用 `--input-file`。
- 报 INVALID_INPUT 时会列出合法枚举（例：`参数 operation 只能是：profile`）。

## 精华评审（topic_review）

只对拥有评审身份的账号有意义。先 `call topic_review.me` 确认身份。评审规则由调用方 Skill 自行负责，`score_consensus` 只返回聚合后的多数票，用来做一致性校准。

## 发布 / 更新 Skill 的正确流程（skill_store.mutate）

1. 新发布：`submission_create`（默认 PUBLIC，返回状态 UPLOADING）→ `submission_upload_url` 拿到地址后上传 ZIP → **必须** `submission_submit`（或 `skill publish <提交ID>`）。
2. 更新已发布的：先 `skill_store.query mine/submissions` 拿到 itemId → `submission_create_update`（或 `skill update <Skill ID> --notes`）→ 上传新包 → 提交。不要用新建发布冒充更新。
3. 状态含义：UPLOADING = 还没提交；PENDING_REVIEW = 待审核；PUBLISHED = 已上架。审核通过前旧版本继续可用。
4. 效果图：`skill images upload/replace/sort`（每张 ≤5MB，最多 6 张，排序时必须给出全部 ID）。

## MCP 接入

`breakout mcp serve` 是 stdio 服务（serverInfo `breakout-official-cli`，协议 2025-06-18），暴露 15 个工具，命名为 `breakout_<能力ID，点号换成下划线>`，例如 `breakout_topic_query`、`breakout_yangclaw_chat`。

```json
{ "mcpServers": { "breakout": { "command": "breakout", "args": ["mcp", "serve"] } } }
```

- Claude Code：`claude mcp add breakout -- breakout mcp serve`
- Windows 上 command 写 `breakout.cmd`，或者写 Go 二进制的绝对路径（`%APPDATA%\npm\node_modules\@aipoju\breakout-cli\node_modules\@aipoju\breakout-cli-win32-x64\bin\breakout.exe`），可以省掉 Node 启动开销。
- 服务器上：MCP 进程继承运行用户的 `~/.breakout`。凭据走文件后端时，要保证 MCP 客户端的环境里也没有 `DBUS_SESSION_BUS_ADDRESS`（见 server-deploy.md）。
- MCP 只有原始能力，没有固定命令里的便利封装（昵称解析、热门 snapshot 提示、collections 统计说明）。Agent 能执行 Shell 时，优先用 CLI 固定命令。
