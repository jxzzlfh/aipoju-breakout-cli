# 返回结构速查（0.1.15 实测）

> `scripts/bk.py` 已按下表自动规整。直接解析 `--json` 时先判断顶层类型。
> 几乎所有对象型返回都带 `_context`：`source`、`linkPolicy`、`websiteUrl`、`websiteLinkPurpose`，主题类还有 `timeZone`、`timestampExplanation`、`topicSync`，组局类有 `costPolicy`，收藏类有 `collectionReportingPolicy`。

## 列表所在路径

| 命令 | 顶层 | 列表路径 | 分页/统计字段 |
|---|---|---|---|
| `topic list` / `mine` | dict | `records` | `total pageNum pageSize` |
| `topic list --hot` | dict | `records` | 另有 `snapshot reset orders` |
| `topic author` | dict | `topics.records` | `topics.total`；`author{fullName,userNumber}` |
| `topic collections` / `collection-history` | dict | `records` | `currentCollectionTopicCount previouslyCollectedTopicCount everCollectedTopicCount collectionSummary` |
| `topic comments` / `replies` | dict（Spring 分页） | `content` | `totalElements number(0 基) size last` |
| `topic categories` | dict | `categories[]{id,name,children[]}` | — |
| `action list` / `action-list` / `camps` | dict | `records` | `total pageNum pageSize` |
| `action mine` | dict | `records`，**为空时这个键不存在** | `total` |
| `action latest` | dict（单个对象） | — | — |
| `group list` / `joined` / `mine` | dict | `records` | `total` |
| `group history` | dict | `records` | `hasMore totalCount organizerCount`（没有 `total`） |
| `heart balance` | dict | — | `aiHeart heartChip heartLite` |
| `heart ledger` | dict | `records` | `total` |
| `heart ranking` / `statistics` | **裸数组** | — | — |
| `medal list` / `stats` | dict | `medals` | `obtained total` |
| `medal catalog` | **裸数组** | — | — |
| `skill catalog` / `submissions` | dict | `records` | `total` |
| `skill library` | **裸数组**（可能是 `[]`） | — | — |
| `skill role` | dict | — | `admin role` |
| `person resolve` | dict | — | `name aliases userNumber role` |
| `yangclaw presets` | dict | `presets[]{question,description}` | — |
| `yangclaw sessions` | dict（Spring 分页） | `content` | `totalElements page(0 基) size last` |
| `capabilities` | dict | `capabilities` | `protocolVersion` |
| 出错 | stderr | `{"error":{code,status,retryable,message},"ok":false}` | 退出码 1 |

## 关键字段

**主题记录**（list/author/mine/detail 字段相同）：`topicId`（数字字符串，后续操作都用它）、`title`（可能为空，这时用 `content` 开头的文字当标题）、`content`、`createdAt`（`+08:00` ISO 格式）、`createdAtEpochMs`、`userFullName`、`userNumber`、`elite`、`totalLikeCount`、`totalCommentCount`、`totalCollectionCount`、`totalCoinCount`、`isLikedByCurrentUser`、`isCollectedByCurrentUser`、`isTippedByCurrentUser`、`audienceCategories`、`tagId`、`websiteUrl`（`https://aipoju.com/topic-details/<topicId>`）、`url`（知识星球原链接，不要拿来替代 websiteUrl）。

**评论记录**：正文字段是 `commentContent`（不是 `content`；`content` 是列表本身的键名）、`id`（UUID）、`parentCommentId`、`rootComment`、`fullName`、`userNumber`、`createdAt`、`commentTime`（两者都是 `+08:00`）、`totalLikeCount`、`likedByCurrentUser`、`websiteUrl`。

**行动营记录**（action list）：`id`（行动营 UUID）、`actionId`、`title`、`subTitle`、`effectiveStatusLabel`/`lifecycleStatusLabel`（等待开始/报名中/进行中/已结束……）、`statusLabel`（后台启停状态，不代表生命周期）、`regStartTimeShanghai`、`regEndTimeShanghai`、`campStartTimeShanghai`、`campEndTimeShanghai`、`price`、`enrollment`/`maxEnrollment`、`coachList`、`websiteUrl`（详情页，不是报名页）。

**组局记录**：`id`（UUID）、`title`、`province`/`city`/`district`（**行政区划代码**，例如 12/1201 = 天津）、`meetingStatus`（数字）+ `statusText`（中文，优先展示它）、`startTimeShanghai`、`endTimeShanghai`、`currentCount`/`maxCount`、`meetingTypeName`、`identityName`、`fullName`（组局官）、`depositRefundRules`、`dinnerDescription`、`websiteUrl`（`/meeting/detail/<id>`）。不再返回 `advisoryFee`/`estimatedCost`。

**Yangclaw 会话**（snake_case）：`session_id`、`title`、`message_count`、`is_current`、`created_atShanghai`、`last_message_atShanghai`、`last_message_preview`。

## 时间口径

- 主题和评论：`createdAt` 等字段已经是 `+08:00` 的上海时间，`*EpochMs` 指同一时刻。官方原话：“不得再次加减 8 小时”。
- 其他模块：数值型 `*Time`/`createdAt` 是 Unix 毫秒（UTC 时刻），CLI 额外附带 `*Shanghai` 字段，展示时用后者。
- 按日期过滤：用 `*EpochMs`，或用带时区的 ISO 字符串比较（`bk.py --days/--since/--until` 已处理）。
