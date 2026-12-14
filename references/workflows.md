# 场景 SOP

所有流程的第一步都是 `python scripts/bk_doctor.py`（退出码为 0 才继续）。写操作要先取得用户同意。

## W1 洋哥 / 大咖近况与日报

```bash
python scripts/bk.py --days 1 --pages 5 --max-chars 400 \
  --fields topicId,title,content,createdAt,totalLikeCount,totalCommentCount,elite,websiteUrl \
  -- topic author --user-number 1 --size 50
python scripts/bk.py --days 1 --pages 10 --fields topicId,title,userFullName,createdAt,websiteUrl -- topic list --size 100
python scripts/bk.py --days 7 --fields topicId,title,userFullName,websiteUrl -- topic list --elite --size 50
```

- `title` 为空时，截取 `content` 开头当标题；每条都用 `[标题](websiteUrl)` 的形式链接。
- 结果偏少时说明“主题每小时同步，可能延迟约 60 分钟”。
- 要看讨论：`bk.py --fields commentContent,fullName,createdAt -- topic comments <topicId> --size 50`。

## W2 按主题领域找干货

```bash
breakout topic categories --json                         # 拿分类树
python scripts/bk.py --pages 2 --fields topicId,title,userFullName,totalLikeCount,websiteUrl \
  -- topic list --category "AI服务" --elite --size 50
python scripts/bk.py --pages 3 -- topic list --hot -k "Claude Code" --size 20   # 热门+关键词，自动带 snapshot
breakout topic list --audience 1 --elite --json          # 职场副业党
```

## W3 找行动营 / 组局

```bash
breakout action latest --json                            # 本期破局行动：报名期、行动期
python scripts/bk.py --fields title,subTitle,effectiveStatusLabel,regStartTimeShanghai,regEndTimeShanghai,campStartTimeShanghai,price,websiteUrl -- action list --size 20
python scripts/bk.py --fields title,statusText,startTimeShanghai,currentCount,maxCount,fullName,websiteUrl \
  -- group list --city 成都 --status 报名中 --size 20
breakout group detail <组局ID> --json
breakout group history <组局官星球编号> --json           # 背调组局官的历史组局
```

回答时只给详情页链接，不推算费用，不编造报名入口。行动营按 `effectiveStatusLabel` 区分“报名中”还是“已结束”。

## W4 行动手册学习计划

1. `breakout capabilities --json`，确认 `action.query` 的枚举里有 `camp_manual`（预习手册是 `camp_preview_manual`）。没有就告诉用户“手册当前未开放或无权限”，到此结束。
2. `breakout action mine --json` 或 `action list` 拿到行动营 `id`。
3. 分段读取：`breakout action manual <id> --limit 50000 --json`，按返回的 `nextOffset` 一直读到结束。
4. 图片：执行返回里的 `downloadCommand`，或 `action manual-image <id> <图片ID> --output ./img/x.png`。
5. 按用户给的“每天可用时间 + 目标”拆成每日任务：学什么、练什么、产出什么。

## W5 Yangclaw（AI 洋哥）

```bash
breakout yangclaw presets --json                         # 首页预置问题
breakout yangclaw ask "如何把我的专业经验做成能收费的产品？" --json        # 新会话
breakout yangclaw ask "继续展开第二点" --session <session_id> --json     # 继续上次的对话
breakout yangclaw sessions --size 20 --json
breakout yangclaw history <session_id> --size 100 --json
```

- 展示 answer 时完整逐字展示，不改写。Agent 自己的点评另起一段，标明“补充”。
- 回答很长时会流式生成。中断后用 `history` 核对是否已生成完整，**不要**换 request-id 重问（会重复消耗）。可以用 `--request-id <固定值>` 保证重试幂等。
- 回答到一半需要停止：`yangclaw stop <requestId>`。

## W6 互动（需要用户同意）

```bash
breakout topic like <topicId> --json
breakout topic collect <topicId> --folder 干货 --json
breakout topic comment <topicId> -c "很有启发，第三点我在…场景验证过" --json
breakout topic comment <topicId> -c "同意" --parent <commentId> --json
breakout topic comment-delete <commentId> --json
```

投币：

```bash
breakout topic coin-status <topicId> --json              # 先看剩余额度
RID=$(python -c "import uuid;print(uuid.uuid4().hex)")   # 32 位，符合 16–64 位规则
breakout topic coin <topicId> --amount 1 --request-id $RID --yes --json
# 超时或结果未知：先查 coin-status；需要重试时仍用同一个 $RID 和同样的 amount
```

## W7 收藏盘点

```bash
breakout topic collections --size 100 --json             # 当前收藏
breakout topic collection-history --size 100 --json      # 历史（逐条带 collectionStatus）
```

报告时分别写“当前收藏 N 个 / 曾收藏现已移除 M 个 / 累计收藏 K 个”。

## W8 发布 / 更新自己的 Skill

```bash
breakout skill role --json
breakout skill submissions --json                        # 拿到 Skill ID 和状态
# 更新已上架的 Skill
breakout skill update <Skill ID> --notes "v2：适配 CLI 0.1.15" --json   # 创建更新提交
#   → 按返回信息上传新的 ZIP（skill mutate submission_upload_url 拿上传地址后 PUT 文件）
breakout skill publish <提交ID> --json                   # 提交审核，必须执行这一步
breakout skill images upload <Skill ID> --file a.png --file b.png --json
```

状态停在 UPLOADING 表示还没提交审核。不要用新建发布冒充更新。

## W9 资产与勋章

```bash
breakout heart balance --json        # aiHeart=AI 之心 heartChip=心片 heartLite=晶体（名称不要改）
python scripts/bk.py --limit 10 --fields fullName,userNumber,heart -- heart ranking
breakout medal list --json           # obtained/total；没获得的勋章 = catalog 减去 list 中已获得的
breakout medal catalog --json
```

## W10 排障

1. `python scripts/bk_doctor.py --json`
2. `breakout doctor --json`，按 `checks[]` 逐项定位（配置文件 / 登录凭据 / 官网能力清单 / 账号会话 / 权限层级）。
3. 需要找官方帮忙时：`breakout doctor --export ./diag`（脱敏 ZIP）。
4. 限流：CLI 已经自动重试过，按提示的秒数等待，不要循环调用。
