#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bk.py — breakout CLI 统一调用器（调用 + 错误归一 + 结构规整 + 翻页 + 日期过滤）

用法：
  python bk.py [选项] -- <breakout 子命令与参数>
  python bk.py <breakout 子命令与参数>            # 无选项时可省略 --

示例：
  python bk.py -- topic list -k 智能体 --size 20
  python bk.py --fields topicId,title,createdAt,websiteUrl -- topic author --user-number 1
  python bk.py --days 1 --pages 5 -- topic author --user-number 1 --size 50
  python bk.py --pages 3 -- topic list --hot --size 20          # 自动回传 snapshot
  python bk.py --max-chars 300 -- topic comments 22258151514821511
  python bk.py --raw -- account show                             # 原样透传

输出（stdout，单个 JSON）：
  成功-列表： {"ok":true,"command":"topic list","meta":{...},"context":{...},"records":[...]}
  成功-对象： {"ok":true,"command":"account show","context":{...},"data":{...}}
  失败：      {"ok":false,"command":"...","error":{"code","message","retryable"},"hint":"..."}

退出码：0 成功；1 其他错误；2 未登录/会话失效；3 限流；4 参数错误；5 未找到 CLI

依赖：仅 Python 标准库（3.8+）。
"""
import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys

TZ_SH = dt.timezone(dt.timedelta(hours=8))
LIST_KEYS = ["records", "content", "medals", "presets", "categories", "capabilities", "items", "list"]
TIME_FIELDS = ["createdAtEpochMs", "publishedAtEpochMs", "commentTimeEpochMs", "createdAt",
               "publishedAtShanghai", "createdAtShanghai", "startTimeShanghai", "updatedAtShanghai",
               "last_message_atShanghai", "created_atShanghai"]
CONTEXT_KEEP = ["websiteUrl", "websiteLinkPurpose", "costPolicy", "topicSync", "collectionReportingPolicy"]
CONTEXT_FULL = CONTEXT_KEEP + ["linkPolicy", "timestampExplanation", "readOnly", "source", "timeZone"]

for s in (sys.stdout, sys.stderr):
    try:
        s.reconfigure(encoding="utf-8")
    except Exception:
        pass


def find_bin():
    env = os.environ.get("BREAKOUT_BIN")
    if env and os.path.exists(env):
        return env
    if os.name == "nt":
        for n in ["breakout.cmd", "breakout.exe", "breakout", "breakout-cli.cmd", "breakout-cli"]:
            p = shutil.which(n)
            if p:
                return p
    else:
        wsl_mount = re.compile(r"^/mnt/[a-z]/")
        for d in os.environ.get("PATH", "").split(os.pathsep):
            if not d or wsl_mount.match(d):
                continue
            for n in ("breakout", "breakout-cli"):
                p = os.path.join(d, n)
                if os.path.isfile(p) and os.access(p, os.X_OK):
                    return p
    for p in (os.path.expanduser("~/.local/bin/breakout"), "/usr/local/bin/breakout"):
        if os.path.isfile(p) and os.access(p, os.X_OK):
            return p
    return None


def run(bin_path, args, timeout):
    if "--json" not in args and "--jsonl" not in args:
        args = args + ["--json"]
    try:
        p = subprocess.run([bin_path] + args, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return 124, "", "timeout after %ss" % timeout


def classify_error(stdout, stderr):
    text = (stderr or "").strip() or (stdout or "").strip()
    err = {"code": "UNKNOWN", "message": text[:800], "retryable": False}
    for chunk in (stderr, stdout):
        try:
            d = json.loads(chunk)
            if isinstance(d, dict) and isinstance(d.get("error"), dict):
                e = d["error"]
                err = {"code": e.get("code", "UNKNOWN"), "status": e.get("status"),
                       "message": e.get("message", ""), "retryable": bool(e.get("retryable"))}
                break
        except Exception:
            continue
    msg = err["message"]
    if "尚未登录" in msg or "未找到有效登录凭据" in msg:
        return err, 2, "未登录。桌面：breakout auth login；服务器/无浏览器：breakout auth login --no-browser，在任意设备打开输出的链接授权"
    if "重放" in msg or "会话已撤销" in msg or "请重新登录" in msg:
        return err, 2, "会话已失效（refresh token 被他处使用或设备被下线）。同一份凭据不能多机共用；在本机重新 breakout auth login --no-browser"
    if err["code"] == "RATE_LIMITED" or "过于频繁" in msg or "rate limit" in msg.lower():
        return err, 3, "被限流。CLI 已自动重试过；按提示的秒数等待后再试，不要循环重试"
    if err["code"] == "INVALID_INPUT" or "accepts" in msg or "unknown flag" in msg or "required flag" in msg:
        return err, 4, "参数错误。错误信息即文档；动态调用先 breakout capabilities describe <能力ID>，固定命令看 breakout <cmd> --help"
    if "不存在" in msg:
        return err, 1, "ID 不存在。topic 系列用列表返回的数字 topicId；评论/组局/行动营/勋章用 UUID；不要用本地 id 或知识星球链接里的 ID"
    if "权限不足" in msg or "FORBIDDEN" in err["code"]:
        return err, 1, "当前账号无权限或该能力在后台关闭，不要绕过"
    return err, 1, ""


def extract(obj, full_context=False):
    """返回 (records|None, meta, context, rest)。records 为 None 表示对象型结果。"""
    meta, context = {}, {}
    if isinstance(obj, list):
        return obj, {"shape": "array"}, context, None
    if not isinstance(obj, dict):
        return None, meta, context, obj
    ctx = obj.get("_context") or {}
    context = {k: ctx[k] for k in (CONTEXT_FULL if full_context else CONTEXT_KEEP) if k in ctx}
    if "websiteUrl" not in context and isinstance(obj.get("websiteUrl"), str):
        context["websiteUrl"] = obj["websiteUrl"]
    body = obj
    if isinstance(obj.get("topics"), dict):
        body = obj["topics"]
        meta["author"] = obj.get("author")
    for k in LIST_KEYS:
        if isinstance(body.get(k), list):
            meta["recordsKey"] = ("topics." if body is not obj else "") + k
            for mk in ("total", "totalElements", "totalCount", "pageNum", "pageSize", "page", "size", "number",
                       "hasMore", "last", "snapshot", "reset", "obtained",
                       "currentCollectionTopicCount", "previouslyCollectedTopicCount", "everCollectedTopicCount",
                       "collectionSummary", "organizerCount"):
                if mk in body:
                    meta[mk] = body[mk]
                elif mk in obj and body is not obj:
                    meta[mk] = obj[mk]
            return body[k], meta, context, None
    if "total" in obj and ("pageNum" in obj or "pageSize" in obj) and not any(k in obj for k in LIST_KEYS):
        meta.update({"recordsKey": "records(absent)", "total": obj.get("total")})
        return [], meta, context, None
    rest = {k: v for k, v in obj.items() if k != "_context"}
    return None, meta, context, rest


def get_path(r, path):
    cur = r
    for p in path.split("."):
        if isinstance(cur, dict):
            cur = cur.get(p)
        else:
            return None
    return cur


def project(records, fields):
    if not fields:
        return records
    fs = [f.strip() for f in fields.split(",") if f.strip()]
    if len(fs) == 1:
        return [get_path(r, fs[0]) for r in records]
    return [{f: get_path(r, f) for f in fs} for r in records]


def truncate(v, n):
    if isinstance(v, str) and len(v) > n:
        return v[:n] + "…(+%d)" % (len(v) - n)
    if isinstance(v, dict):
        return {k: truncate(x, n) for k, x in v.items()}
    if isinstance(v, list):
        return [truncate(x, n) for x in v]
    return v


def record_time(r):
    if not isinstance(r, dict):
        return None
    for f in TIME_FIELDS:
        v = r.get(f)
        if isinstance(v, (int, float)) and v > 1e11:
            return dt.datetime.fromtimestamp(v / 1000, TZ_SH)
        if isinstance(v, str) and len(v) >= 19 and v[4] == "-":
            try:
                t = dt.datetime.fromisoformat(v.replace("Z", "+00:00"))
                return t if t.tzinfo else t.replace(tzinfo=TZ_SH)
            except ValueError:
                continue
    return None


def parse_day(s, end=False):
    t = dt.datetime.fromisoformat(s)
    if t.tzinfo is None:
        t = t.replace(tzinfo=TZ_SH)
    if end and len(s) <= 10:
        t = t + dt.timedelta(days=1)
    return t


def set_flag(args, flag, value):
    out, skip = [], False
    for i, a in enumerate(args):
        if skip:
            skip = False
            continue
        if a == flag:
            skip = True
            continue
        if a.startswith(flag + "="):
            continue
        out.append(a)
    return out + [flag, str(value)]


def get_flag(args, flag, default=None):
    for i, a in enumerate(args):
        if a == flag and i + 1 < len(args):
            return args[i + 1]
        if a.startswith(flag + "="):
            return a.split("=", 1)[1]
    return default


def main():
    argv = sys.argv[1:]
    if "--" in argv:
        i = argv.index("--")
        own, cli = argv[:i], argv[i + 1:]
    else:
        own, cli = [], argv
    ap = argparse.ArgumentParser(description="breakout CLI 统一调用器", usage="bk.py [选项] -- <breakout 参数>")
    ap.add_argument("--fields", help="只保留记录字段，逗号分隔，支持点路径；单字段输出值数组")
    ap.add_argument("--limit", type=int, help="最多输出 N 条记录")
    ap.add_argument("--max-chars", type=int, help="截断超长字符串字段（正文/评论）以节省上下文")
    ap.add_argument("--pages", type=int, default=1, help="自动翻页，最多 N 页（热门列表自动回传 snapshot）")
    ap.add_argument("--days", type=int, help="只保留近 N 天（含今天，上海时区）的记录")
    ap.add_argument("--since", help="起始日期/时间（上海时区），如 2026-12-01")
    ap.add_argument("--until", help="结束日期（含当天），如 2026-12-14")
    ap.add_argument("--timeout", type=int, default=120, help="单次调用超时秒数")
    ap.add_argument("--full-context", action="store_true", help="保留 _context 全部策略文本（linkPolicy 等）")
    ap.add_argument("--raw", action="store_true", help="原样输出 CLI 的 JSON，不做规整")
    ap.add_argument("--pretty", action="store_true", help="缩进输出")
    opt = ap.parse_args(own)
    if not cli:
        ap.print_help()
        sys.exit(4)

    bin_path = find_bin()
    if not bin_path:
        print(json.dumps({"ok": False, "error": {"code": "CLI_NOT_FOUND", "message": "未找到 breakout"},
                          "hint": "npm install -g @aipoju/breakout-cli@latest，或运行 scripts/install_server.sh"},
                         ensure_ascii=False))
        sys.exit(5)

    command = " ".join(a for a in cli[:3] if not a.startswith("-"))
    indent = 2 if opt.pretty else None

    since = until = None
    if opt.days:
        today = dt.datetime.now(TZ_SH).replace(hour=0, minute=0, second=0, microsecond=0)
        since = today - dt.timedelta(days=opt.days - 1)
    if opt.since:
        since = parse_day(opt.since)
    if opt.until:
        until = parse_day(opt.until, end=True)

    all_records, meta, context, rest = [], {}, {}, None
    page = int(get_flag(cli, "--page", 1))
    snapshot = None
    args = list(cli)
    for n in range(max(1, opt.pages)):
        if opt.pages > 1:
            args = set_flag(args, "--page", page)
            if snapshot:
                args = set_flag(args, "--snapshot", snapshot)
        code, out, err = run(bin_path, args, opt.timeout)
        if code != 0:
            e, ec, hint = classify_error(out, err)
            if n > 0:
                meta["stoppedByError"] = e
                break
            print(json.dumps({"ok": False, "command": command, "error": e, "hint": hint}, ensure_ascii=False, indent=indent))
            sys.exit(ec)
        try:
            obj = json.loads(out)
        except json.JSONDecodeError:
            print(json.dumps({"ok": True, "command": command, "text": out.strip()}, ensure_ascii=False, indent=indent))
            return
        if opt.raw and opt.pages <= 1:
            print(json.dumps(obj, ensure_ascii=False, indent=indent))
            return
        records, m, c, rest = extract(obj, opt.full_context)
        context = context or c
        if records is None:
            break
        meta.update(m)
        all_records.extend(records)
        meta["pagesFetched"] = n + 1
        size = int(get_flag(args, "--size", 20))
        if m.get("reset"):
            meta["warning"] = "热门列表快照已重置（reset=true），已停止翻页；从返回页码重新开始"
            break
        snapshot = m.get("snapshot") or snapshot
        oldest = min((t for t in (record_time(r) for r in records) if t), default=None)
        if since and oldest and oldest < since and "--hot" not in args:
            break
        total = m.get("total") or m.get("totalElements") or m.get("totalCount")
        if (not records or len(records) < size or m.get("last") is True or m.get("hasMore") is False
                or (isinstance(total, int) and len(all_records) >= total)):
            break
        page += 1

    if rest is not None and not all_records:
        print(json.dumps({"ok": True, "command": command, "context": context, "data": rest},
                         ensure_ascii=False, indent=indent))
        return

    if since or until:
        kept = []
        for r in all_records:
            t = record_time(r)
            if t is None or ((since is None or t >= since) and (until is None or t < until)):
                kept.append(r)
        meta["dateFilter"] = {"since": since.isoformat() if since else None,
                              "until": until.isoformat() if until else None,
                              "before": len(all_records), "after": len(kept)}
        all_records = kept
    if opt.limit:
        all_records = all_records[: opt.limit]
    recs = project(all_records, opt.fields)
    if opt.max_chars:
        recs = truncate(recs, opt.max_chars)
    meta["count"] = len(recs)
    print(json.dumps({"ok": True, "command": command, "meta": meta, "context": context, "records": recs},
                     ensure_ascii=False, indent=indent))


if __name__ == "__main__":
    main()
