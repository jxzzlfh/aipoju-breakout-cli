# Changelog

## [2.0.0] - 2026-12-14

基于 breakout CLI 0.1.15 从零重建，不兼容 0.1.x 版本的脚本。

### Added
- 覆盖 0.1.15 新增能力：`yangclaw`（AI 洋哥）、`topic coin/coin-status/categories`、`topic list --elite/--hot/--snapshot/--category/--audience/--tag-id`、`action action-list/preview-manual`、`skill update/images`、`topic_review.*`。
- `scripts/bk.py`：统一调用器，取代 parse_output/parse_comments/filter_topics。
- `scripts/bk_doctor.py`：取代 check_env，新增凭据后端识别、token 有效期读取、`--keepalive` 保活和 webhook 告警。
- `scripts/install_server.sh`：服务器一键安装（支持不装 Node、npmmirror 镜像）、`--no-browser` 授权、保活 cron。
- `references/server-deploy.md`：实测的授权机制（文件后端、20 小时/180 天、refresh 轮换、重放检测），以及迁移、systemd、Docker、Windows 计划任务的配置。
- 融合 CLI 内置官方 Skill 的路由规则和展示规则（websiteUrl、组局费用、Yangclaw 逐字展示、行动营命名、收藏口径）。

### Removed / Fixed
- 删除旧 T1 “时间差 8 小时、以写入接口为准”：0.1.15 已统一为 `+08:00`，照旧规则做会出错。
- 删除“如实返回 advisoryFee”：CLI 已不返回预估费用。
- 能力 ID 更新：`skill.*` → `skill_store.*`，`heart.query` → `ai_heart.query`。
