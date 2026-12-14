# breakout 0.1.15 命令全表

> 来源：0.1.15 实机 `breakout <cmd> <sub> --help` 全量导出（2026-12-14）。
> 全局：`--json` 机器可读；`-h/--help`。分页默认 `--page 1 --size 20`。
> 限流：安全请求按服务端等待时间自动重试，单次最多 2 次、累计等待 ≤65 秒，超限会返回需要等待的秒数。
> 标 ✍ 的是写操作，执行前需要用户同意。

## 账号与运维

| 命令 | 参数 | 说明 |
|---|---|---|
| `auth login` | `--no-browser` | 设备授权登录。`--no-browser` 不自动打开浏览器，在任意设备上访问输出的链接即可 |
| `auth status` | — | 登录身份与会员有效期。未登录时退出码 1，stderr 输出纯文本 |
| `auth logout` | — | 退出当前账号（迁移或下线机器前先执行） |
| `account show` | — | 账号信息，附 `_context.websiteUrl` |
| `config show` | — | `baseUrl`（默认 `https://aipoju.com/server`）、`deviceId`，不含凭据 |
| `config set-endpoint <地址>` ✍ | — | 修改 API 地址（一般不要改） |
| `doctor` | `--export <文件或目录>` | 检查配置、凭据、能力清单、会话、权限层级；`--export` 导出脱敏诊断 ZIP |
| `update` ✍ | `--check-only` | 检查/更新“独立安装”的 CLI。npm 安装的用 `npm i -g @aipoju/breakout-cli@latest` |
| `version` | — | 版本号，`--json` 输出 `{version}` |
| `completion <bash\|zsh\|fish\|powershell>` | — | 生成 Shell 补全脚本 |
| `integrate codex` ✍ | `--remove` | 向 Codex 安装或移除 CLI 内置的官方 Skill |
| `mcp serve` | — | stdio MCP 服务，由 MCP 客户端负责拉起 |

## 能力（动态）

| 命令 | 参数 | 说明 |
|---|---|---|
| `capabilities` | — | 当前账号可用能力（0.1.15 共 15 项，协议 1.0） |
| `capabilities describe <能力ID>` | — | 说明、risk、requiredRole、inputSchema |
| `call <能力ID>` | `--input <JSON>`、`--input-file <路径>`、`--set k=v`（可重复，覆盖 JSON；自动转换 int/bool） | 按服务端 Schema 调用 |
| `<模块> query <操作>` / `<模块> mutate <操作>` | 同 `call` | topic/action/group/medal/skill 各自的通用通道 |

## topic — 官网主题

| 命令 | 参数 | 说明 |
|---|---|---|
| `topic list` | `-k`、`--elite`（`--elite=false` 只看非精华）、`--hot`、`--snapshot`、`--category <ID或完整名称>`、`--audience 1-4`、`--tag-id`、`--page`、`--size 1-100` | 搜索 / 最新 / 精华 / 热门，可以组合使用 |
| `topic categories` | — | 可见分类树（一级分类及其子分类，ID 为 UUID） |
| `topic author` | `--user-number`（精确）、`--nickname`（精确；洋哥/findyi/易洋 → 1）、`-k`、`--page`、`--size` | 作者主题 |
| `topic mine` | `-k`、`--page`、`--size` | 我的主题 |
| `topic detail <topicId>` | — | 详情（正文、互动数、当前用户状态） |
| `topic like/unlike <topicId>` ✍ | — | 幂等设置点赞状态 |
| `topic like-status <topicId>` | — | 点赞状态 |
| `topic collect <topicId>` ✍ | `--folder <收藏夹名>` | 幂等收藏 |
| `topic uncollect <topicId>` ✍ | — | 幂等取消收藏 |
| `topic collection-status <topicId>` | — | 收藏状态 |
| `topic collections` | `--page`、`--size` | 当前仍在收藏夹里的主题 |
| `topic collection-history` | `--page`、`--size` | 累计收藏历史（逐条带 `collectionStatus`） |
| `topic comments <topicId>` | `--page`、`--size` | 评论列表 |
| `topic replies <commentId>` | `--page`、`--size` | 某条评论的回复 |
| `topic comment <topicId>` ✍ | `-c/--content`、`--parent <commentId>` | 发评论或回复（parent 必须属于同一主题） |
| `topic comment-delete <commentId>` ✍ | — | 删除自己的评论 |
| `topic comment-like/comment-unlike <commentId>` ✍ | — | 幂等设置评论点赞 |
| `topic coin <topicId>` ✍❗ | `--amount 1-3`、`--request-id <16-64位>`、`--yes`（必填） | 投破局币，不可撤销 |
| `topic coin-status <topicId>` | — | 本人已投数量和剩余额度 |
| `topic query/mutate <操作>` | 同 `call` | 原始通道（固定命令能覆盖的就不要用） |

`--audience`：1 职场副业党，2 创业/自由职业/个体户，3 企业家/中高管，4 职场进阶者。

## action — 破局行动（只读，不能报名或打卡）

| 命令 | 参数 | 说明 |
|---|---|---|
| `action list` | `-k`、`--page`、`--size` | 近期可用行动营，每条都带详情页 `websiteUrl` |
| `action latest` | — | 最新一期破局行动（报名期、行动期、生命周期状态） |
| `action action-list` | `-k`、`--page`、`--size` | 行动批次列表（仅在用户明确问批次时用） |
| `action camps` / `action camp <行动营ID>` | `-k`、`--page`、`--size` | 兼容旧命令名的行动营列表和详情 |
| `action mine` | `-k`、`--page`、`--size` | 我参加过的行动营（为空时没有 `records` 键） |
| `action manual <行动营ID>` | `--limit`（默认 12000，最大 50000）、`--offset` | 行动手册，默认关闭，需要权限 |
| `action manual-image <行动营ID> <图片ID>` | `--output <路径>`（不覆盖已有文件） | 下载手册图片 |
| `action preview-manual <行动营ID>` | `--limit`、`--offset` | 预习手册：开关独立，只在报名开始到开营之间开放 |
| `action preview-manual-image <行动营ID> <图片ID>` | `--output` | 下载预习手册图片 |
| `action query <操作>` | 同 `call` | `list mine action_list latest latest_by_identity time camps camp_detail camp_manual camp_preview_manual camp_status camp_role coaches` |

## group — 组局（只读，不能报名、创建或打卡）

| 命令 | 参数 | 说明 |
|---|---|---|
| `group list` | `--province`、`--city`、`--district`（名称或行政区划代码，如 北京/11/110000、海淀/110108）、`--status`（报名中/1、已结束/3 等）、`--meeting-type-id`、`--identity`、`-k`（只搜标题或组局官昵称）、`--page`、`--size` | 公开组局列表 |
| `group detail <组局ID>` | — | 详情 |
| `group joined` | `--page`、`--size` | 我参与的组局 |
| `group mine` | `--page`、`--size` | 我发起的组局 |
| `group history <星球编号>` | 无分页参数 | 某用户的公开组局足迹 |
| `group query <操作>` | 同 `call` | `list detail mine joined history city_summary featured_cities ranking featured` |

## heart / medal / person

| 命令 | 参数 | 说明 |
|---|---|---|
| `heart balance` | — | `aiHeart`（AI 之心）/`heartChip`（心片）/`heartLite`（晶体） |
| `heart ledger` | `-k`、`--page`、`--size` | 明细 |
| `heart ranking` | — | 排行榜（返回裸数组，约 700 条） |
| `heart statistics` | — | 统计（返回裸数组） |
| `medal list` | `-k`、`--page`、`--size` | 我的勋章（`medals`、`obtained`、`total`） |
| `medal catalog` | — | 勋章目录（返回裸数组） |
| `medal stats` | — | 统计 |
| `medal detail <勋章ID>` | — | 详情 |
| `medal query <操作>` | 同 `call` | `mine catalog stats detail` |
| `person resolve <姓名或别名>` | 位置参数 | 内置人物（目前只有 洋哥/findyi/易洋 → 编号 1，创始人） |

## skill — Skill 商城与发布

| 命令 | 参数 | 说明 |
|---|---|---|
| `skill role` | — | `{admin, role}`，如 普通作者 |
| `skill catalog` | `-k`、`--page`、`--size` | 浏览商城（约 380 个） |
| `skill library` | — | 已安装（可能是 `[]`） |
| `skill install <Skill ID>` ✍ | — | 安装 |
| `skill submissions` | `-k`、`--page`、`--size` | 我发布的 Skill |
| `skill publish <提交ID>` ✍ | — | 把已上传的包提交审核 |
| `skill update <Skill ID>` ✍ | `--notes`、`--request-id` | 为已发布的 Skill 创建更新提交，上传新包后再提交审核 |
| `skill rename <Skill ID>` ✍ | `--name` | 修改中文显示名 |
| `skill logo <技术名称>` ✍ | `--object <已上传对象Key>` / `--clear` | 修改 Logo |
| `skill images list <Skill ID>` | — | 效果图和图片 ID |
| `skill images upload <Skill ID>` ✍ | `--file`（可重复） | PNG/JPG/WebP，每张 ≤5MB，最多 6 张 |
| `skill images replace <Skill ID> <图片ID>` ✍ | `--file` | 替换，失败时保留原图 |
| `skill images sort <Skill ID>` ✍ | `--ids a,b,c`（必须包含全部图片） | 排序 |
| `skill query <操作>` | 同 `call` | `catalog discovery popular monthly_popular weekly_new detail images categories library comments owned_visibility submissions submission review_mode audience_users` |
| `skill mutate <操作>` ✍ | 同 `call` | 见 capabilities.md 中的 `skill_store.mutate` |
| `skill admin images ...` | — | 管理员专用（按角色开放） |

## yangclaw — AI 洋哥（别名 `ai-yangge`）

| 命令 | 参数 | 说明 |
|---|---|---|
| `yangclaw presets` | — | 首页预置问题（question、description），不会发起对话 |
| `yangclaw sessions` | `--page`、`--size 1-100` | 本人会话（Spring 分页，字段为 snake_case） |
| `yangclaw history <session_id>` | `--page`、`--size` | 会话消息（按时间正序） |
| `yangclaw new` ✍ | `--title`、`--request-id` | 新建空会话（不切换官网的当前会话） |
| `yangclaw ask "<问题>"` ✍ | `--session <session_id>`、`--request-id`、`--jsonl` | 提问。`--json` 返回最终完整答案；`--jsonl` 输出 session/delta/result/complete 事件 |
| `yangclaw stop <requestId>` | — | 停止本人通过 CLI 发起的回答 |
