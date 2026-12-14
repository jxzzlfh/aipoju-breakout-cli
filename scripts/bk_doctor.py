#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
bk_doctor.py — breakout CLI 自检 + 授权健康度 + 续期保活

用法：
  python bk_doctor.py                     # 人类可读报告
  python bk_doctor.py --json              # JSON 报告
  python bk_doctor.py --keepalive         # 发起一次鉴权调用，access token 过期时由 CLI 自动轮换 refresh token
  python bk_doctor.py --keepalive --quiet --warn-days 14 \
      --webhook https://open.feishu.cn/... --webhook-type feishu   # cron 用：仅异常时推送

退出码：
  0 就绪；1 未找到 CLI；2 未登录/会话失效；3 其他错误；4 告警（凭据或会员即将到期、版本过旧）

安全：只读取 token 的 exp/iat 声明，绝不输出 token 本身。
依赖：仅 Python 标准库（3.8+）。
"""
import argparse
import base64
import datetime as dt
import json
import os
import platform
import socket
import subprocess
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bk import find_bin, classify_error  # noqa: E402

MIN_VERSION = (0, 1, 15)
TZ_SH = dt.timezone(dt.timedelta(hours=8))
CRED_FILE = os.path.join(os.path.expanduser("~"), ".breakout", "credentials.json")

for s in (sys.stdout, sys.stderr):
    try:
        s.reconfigure(encoding="utf-8")
    except Exception:
        pass


def run(bin_path, args, timeout=60):
    try:
        p = subprocess.run([bin_path] + args, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=timeout)
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except subprocess.TimeoutExpired:
        return 124, "", "timeout"


def jwt_exp(token):
    try:
        seg = token.split(".")[1]
        claims = json.loads(base64.urlsafe_b64decode(seg + "=" * (-len(seg) % 4)))
        return dt.datetime.fromtimestamp(claims["exp"], TZ_SH)
    except Exception:
        return None


def days_left(t):
    return None if t is None else round((t - dt.datetime.now(TZ_SH)).total_seconds() / 86400, 1)


def credential_info(logged_in):
    if os.path.isfile(CRED_FILE):
        info = {"backend": "file", "path": CRED_FILE}
        try:
            mode = oct(os.stat(CRED_FILE).st_mode & 0o777)
            info["mode"] = mode
            d = json.load(open(CRED_FILE, encoding="utf-8"))
            a, r = jwt_exp(d.get("accessToken", "")), jwt_exp(d.get("refreshToken", ""))
            info.update({
                "accessExpires": a.isoformat() if a else None,
                "refreshExpires": r.isoformat() if r else None,
                "refreshDaysLeft": days_left(r),
            })
        except Exception as exc:  # noqa: BLE001
            info["error"] = "读取失败：%s" % exc
        return info
    if not logged_in:
        return {"backend": "none", "store": "未找到凭据（未登录或已退出）"}
    sysname = platform.system()
    store = {"Windows": "Windows 凭据管理器（breakout-cli:access-token / refresh-token）",
             "Darwin": "macOS 钥匙串（service=breakout-cli）"}.get(sysname, "Secret Service（D-Bus 钥匙串）")
    return {"backend": "keyring", "store": store,
            "note": "钥匙串后端无法读取到期时间；refresh token 有效期约 180 天，每次自动刷新后重新计时"}


def notify(url, kind, text):
    if kind == "feishu":
        body = {"msg_type": "text", "content": {"text": text}}
    elif kind == "wecom":
        body = {"msgtype": "text", "text": {"content": text}}
    elif kind == "dingtalk":
        body = {"msgtype": "text", "text": {"content": text}}
    else:
        body = {"text": text}
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"),
                                 headers={"Content-Type": "application/json"})
    try:
        urllib.request.urlopen(req, timeout=10).read()
    except Exception as exc:  # noqa: BLE001
        print("webhook 推送失败：%s" % exc, file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description="breakout CLI 自检与授权保活")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--keepalive", action="store_true", help="发起一次鉴权调用以触发 token 自动轮换")
    ap.add_argument("--no-update-check", action="store_true", help="跳过 update --check-only（离线/省时）")
    ap.add_argument("--warn-days", type=float, default=14, help="refresh token 或会员剩余天数低于此值时告警")
    ap.add_argument("--quiet", action="store_true", help="仅在异常/告警时输出")
    ap.add_argument("--webhook", help="异常/告警时推送的 webhook 地址")
    ap.add_argument("--webhook-type", default="feishu", choices=["feishu", "wecom", "dingtalk", "generic"])
    opt = ap.parse_args()

    rep = {"host": socket.gethostname(), "time": dt.datetime.now(TZ_SH).isoformat(timespec="seconds"),
           "checks": [], "warnings": []}
    code = 0

    def check(name, ok, msg):
        rep["checks"].append({"name": name, "ok": ok, "message": msg})

    bin_path = find_bin()
    if not bin_path:
        check("CLI", False, "未找到 breakout。npm install -g @aipoju/breakout-cli@latest 或 scripts/install_server.sh")
        code = 1
    else:
        rep["cli"] = bin_path
        c, out, err = run(bin_path, ["version", "--json"])
        ver = None
        try:
            ver = json.loads(out).get("version")
        except Exception:
            ver = out or None
        rep["version"] = ver
    if bin_path and not ver:
        check("CLI", False, "%s 无法运行：%s" % (bin_path, (err or out)[:200]))
        code = 1
        bin_path = None
    if bin_path:
        try:
            vt = tuple(int(x) for x in str(ver).split(".")[:3])
            if vt < MIN_VERSION:
                rep["warnings"].append("CLI %s 低于本 Skill 基准 0.1.15，部分命令可能不存在" % ver)
        except Exception:
            pass
        check("CLI", True, "%s（%s）" % (ver, bin_path))

        if not opt.no_update_check:
            c, out, err = run(bin_path, ["update", "--check-only", "--json"], timeout=30)
            try:
                u = json.loads(out)
                rep["latestVersion"] = u.get("latestVersion")
                if u.get("updateAvailable"):
                    rep["warnings"].append("有新版本 %s（npm 安装：npm i -g @aipoju/breakout-cli@latest；独立安装：breakout update）"
                                           % u.get("latestVersion"))
            except Exception:
                pass

        probe = ["account", "show", "--json"] if opt.keepalive else ["auth", "status", "--json"]
        c, out, err = run(bin_path, probe)
        if c == 0:
            try:
                d = json.loads(out)
                exp = d.get("expireTimeShanghai")
                rep["account"] = {"fullName": d.get("fullName"), "userNumber": d.get("userNumber"),
                                  "memberExpire": exp}
                mdays = days_left(dt.datetime.fromisoformat(exp)) if exp else None
                rep["account"]["memberDaysLeft"] = mdays
                if mdays is not None and mdays < opt.warn_days:
                    rep["warnings"].append("破局会员 %s 天后到期（%s），到期后 CLI 能力受限" % (mdays, exp))
                check("登录", True, "%s（编号 %s），会员至 %s" % (d.get("fullName"), d.get("userNumber"), exp))
            except Exception:
                check("登录", False, "auth status 返回无法解析")
                code = 3
        else:
            e, ec, hint = classify_error(out, err)
            check("登录", False, "%s %s" % (e.get("message", ""), hint))
            code = 2 if ec == 2 else 3

        cred = credential_info(code == 0)
        rep["credential"] = cred
        rd = cred.get("refreshDaysLeft")
        if rd is not None and rd < opt.warn_days:
            rep["warnings"].append("refresh token 剩余 %s 天；只要期间有任意一次鉴权调用就会自动续 180 天" % rd)
        if cred.get("backend") == "file" and cred.get("mode") not in (None, "0o600") and os.name != "nt":
            rep["warnings"].append("凭据文件权限为 %s，应为 600：chmod 600 %s" % (cred.get("mode"), CRED_FILE))

    if code == 0 and rep["warnings"]:
        code = 4
    rep["status"] = {0: "ready", 1: "cli_missing", 2: "auth_required", 3: "error", 4: "warning"}[code]

    if opt.webhook and code != 0:
        lines = ["[breakout] %s @ %s" % (rep["status"], rep["host"])]
        lines += ["- %s: %s" % (c["name"], c["message"]) for c in rep["checks"] if not c["ok"]]
        lines += ["- %s" % w for w in rep["warnings"]]
        if code == 2:
            lines.append("处理：ssh 到该机器执行 breakout auth login --no-browser，在任意设备打开链接授权")
        notify(opt.webhook, opt.webhook_type, "\n".join(lines))

    if opt.quiet and code == 0:
        sys.exit(0)
    if opt.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print("===== breakout 自检 @ %s =====" % rep["host"])
        for c in rep["checks"]:
            print("%s %s: %s" % ("✅" if c["ok"] else "❌", c["name"], c["message"]))
        cred = rep.get("credential") or {}
        if cred.get("backend") == "file":
            print("🔑 凭据: 文件 %s，refresh 到期 %s（剩 %s 天）" % (cred.get("path"), cred.get("refreshExpires"),
                                                          cred.get("refreshDaysLeft")))
        elif cred:
            print("🔑 凭据: %s" % cred.get("store"))
        for w in rep["warnings"]:
            print("⚠️  %s" % w)
        print("状态: %s (exit=%d)" % (rep["status"], code))
    sys.exit(code)


if __name__ == "__main__":
    main()
