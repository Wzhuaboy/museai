# 当前脚本来自于 http://script.345yun.cn 脚本库下载！
# 当前脚本来自于 http://2.345yun.cn 脚本库下载！
# 当前脚本来自于 http://2.345yun.cc 脚本库下载！
# 脚本库官方QQ群1群: 429274456
# 脚本库官方QQ群2群: 1077801222
# 脚本库官方QQ群3群: 433030897
# 脚本库中的所有脚本文件均来自热心网友上传和互联网收集。
# 脚本库仅提供文件上传和下载服务，不提供脚本文件的审核。
# 您在使用脚本库下载的脚本时自行检查判断风险。
# 所涉及到的 账号安全、数据泄露、设备故障、软件违规封禁、财产损失等问题及法律风险，与脚本库无关！均由开发者、上传者、使用者自行承担。

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""

邀请码：https://jiupxl.top/user/register?invite_id=gnZ13K-md9qAeqKvf3eErn18ea2DeHKf
Ai短剧优选（jiupxl.top）多账号签到巡检脚本

依据抓包 Stream-2026-12-22 18:00:58.har 的接口口径编写：
  POST /api/login       表单 phone + password -> token
  GET  /api/clock       签到状态（has_signed / can_clock / clock_count / clock_days / 15天30天奖励资格）
  POST /api/clock_today 每日签到（空表单 + token 头，仅未签到时执行）
  GET  /api/task        团队任务（task_level[].can_receive / received / finshed_task）
  GET  /api/wxtask      微信任务（today_task / history_tasks）

★ 操作边界（代码层面强制）：
  1. _request() 只允许 READONLY_PATHS 内的 GET 与唯一写接口 POST /api/clock_today（每日签到），
     无法调用 /api/receive_task、/api/cash、/api/buy_product 等任何其他写接口。
  2. 不读取、不修改、不提交 invite_id（上级/邀请关系），仅在日志中只读展示当前邀请人。
  3. 不执行团队任务领奖、购买、提现、分销关系变更等任何资金或关系操作。
  4. 签到双口径核验：接口 status=1 仅算受理，复查 /api/clock 的 has_signed 与 clock_count
     确认真实到账后才报成功，不谎报。
  5. 手机号输出脱敏，日志不打印明文密码。

账号配置：默认直接使用脚本内置 ACCOUNTS 账号池（见下方常量，直接改这里即可增删账号）。
如需临时覆盖，可设置环境变量或外部配置文件（按优先级）：
  1) 环境变量 JIUPXL_ACCOUNTS：
     JSON 数组 '[{"phone":"138...","password":"..."}]'
     或文本 '138...,pwd;139...,pwd2'（也支持冒号分隔）
  2) 同目录 jiupxl_accounts.json（可用 JIUPXL_ACCOUNTS_FILE 指定路径）
  3) 环境变量 JIUPXL_PHONE + JIUPXL_PASSWORD（单账号）

环境变量：
  JIUPXL_MIN_DELAY / JIUPXL_MAX_DELAY   账号间随机间隔秒数（默认 3 ~ 8）
  JIUPXL_TIMEOUT                        单次请求超时（默认 15）
  JIUPXL_DRY_RUN=1                      仅打印将执行的巡检计划，不发网络请求
  JIUPXL_NO_SIGN=1                      关闭自动签到，回到纯只读巡检
  QYWX_KEY                              企微机器人 key，设置后推送汇总
"""

import datetime
import gzip
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://jiupxl.top"
UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_7 like Mac OS X) AppleWebKit/605.1.15 "
      "(KHTML, like Gecko) Version/18.7 Mobile/15E148 Safari/604.1")

READONLY_PATHS = frozenset({"/api/clock", "/api/task", "/api/wxtask"})
SIGN_PATH = "/api/clock_today"  # 唯一允许的写操作：每日签到

MIN_DELAY = float(os.environ.get("JIUPXL_MIN_DELAY", "3") or 3)
MAX_DELAY = float(os.environ.get("JIUPXL_MAX_DELAY", "8") or 8)
TIMEOUT = float(os.environ.get("JIUPXL_TIMEOUT", "15") or 15)
DRY_RUN = os.environ.get("JIUPXL_DRY_RUN", "0") == "1"
AUTO_SIGN = os.environ.get("JIUPXL_NO_SIGN", "0") != "1"
QYWX_KEY = os.environ.get("QYWX_KEY", "")
ACCOUNT_FILE = os.environ.get(
    "JIUPXL_ACCOUNTS_FILE",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "jiupxl_accounts.json"),
)

# ★ 内置账号池：直接在这里增删账号，多账号按顺序串行巡检（账号间随机间隔）
ACCOUNTS = [
    {"phone": "18", "password": "Y2y"},
    {"phone": "1809", "password": "Y52y"},
]


def log(msg, ok=False):
    tag = "✅" if ok else "⏺️"
    print(f"[{datetime.datetime.now():%H:%M:%S}] {tag} {msg}", flush=True)


def mask_phone(phone):
    s = str(phone or "")
    return s[:3] + "****" + s[-4:] if len(s) >= 7 else "***"


def load_accounts():
    """加载多账号；返回 [{phone, password}]，不输出任何明文密码。"""
    raw = os.environ.get("JIUPXL_ACCOUNTS", "").strip()
    if raw:
        try:
            data = json.loads(raw)
            if isinstance(data, list):
                return [a for a in (
                    {"phone": str(x.get("phone") or x.get("username") or "").strip(),
                     "password": str(x.get("password") or "").strip()}
                    for x in data if isinstance(x, dict)
                ) if a["phone"] and a["password"]]
        except json.JSONDecodeError:
            pass
        out = []
        for item in re.split(r"[;\n]+", raw):
            item = item.strip()
            if not item:
                continue
            parts = re.split(r"[,:\t]", item, maxsplit=1)
            if len(parts) == 2 and parts[0].strip() and parts[1].strip():
                out.append({"phone": parts[0].strip(), "password": parts[1].strip()})
        if out:
            return out

    if os.path.isfile(ACCOUNT_FILE):
        with open(ACCOUNT_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return [{"phone": str(x.get("phone") or x.get("username") or "").strip(),
                     "password": str(x.get("password") or "").strip()}
                    for x in data if isinstance(x, dict)
                    and (x.get("phone") or x.get("username")) and x.get("password")]

    phone = os.environ.get("JIUPXL_PHONE", "").strip()
    password = os.environ.get("JIUPXL_PASSWORD", "").strip()
    if phone and password:
        return [{"phone": phone, "password": password}]

    # 默认使用脚本内置账号池
    builtin = [{"phone": str(x.get("phone") or "").strip(),
                "password": str(x.get("password") or "").strip()}
               for x in ACCOUNTS if isinstance(x, dict)
               and x.get("phone") and x.get("password")
               and "改成" not in str(x.get("phone"))]
    if builtin:
        return builtin
    log("内置 ACCOUNTS 为空，且未找到外部账号配置")
    return []


def _request(method, path, token=None, form=None):
    allowed = (method == "GET" and path in READONLY_PATHS) or (method == "POST" and path == SIGN_PATH)
    if not allowed:
        raise RuntimeError(f"拒绝非白名单请求: {method} {path}")
    headers = {
        "Accept": "application/json, text/plain, */*",
        "Accept-Encoding": "gzip",
        "User-Agent": UA,
        "Referer": BASE + ("/user/checkin" if path == SIGN_PATH else "/user"),
    }
    if token:
        headers["token"] = token
    data = None
    if form is not None:
        data = urllib.parse.urlencode(form).encode()
        headers["Content-Type"] = "application/x-www-form-urlencoded"
        headers["Origin"] = BASE
        if path != SIGN_PATH:
            headers["Referer"] = BASE + "/user/login?redirect=/user"
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        raw = resp.read()
        if raw[:2] == b"\x1f\x8b":
            raw = gzip.decompress(raw)
    return json.loads(raw.decode("utf-8", "replace"))


def login(phone, password):
    """仅用于获取 token；登录响应内含 user 基础信息。"""
    form = {"phone": phone, "password": password}
    headers = {
        "Accept": "application/json, text/plain, */*",
        "Accept-Encoding": "gzip",
        "Content-Type": "application/x-www-form-urlencoded",
        "Origin": BASE,
        "User-Agent": UA,
        "Referer": BASE + "/user/login?redirect=/user",
    }
    req = urllib.request.Request(
        BASE + "/api/login",
        data=urllib.parse.urlencode(form).encode(),
        headers=headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        raw = resp.read()
        if raw[:2] == b"\x1f\x8b":
            raw = gzip.decompress(raw)
    return json.loads(raw.decode("utf-8", "replace"))


def do_clock(token):
    """未签到时执行每日签到：POST /api/clock_today（空表单 + token 头）。"""
    return _request("POST", SIGN_PATH, token, form={})


def inspect_one(idx, acc):
    phone, password = acc["phone"], acc["password"]
    tag = f"[{idx}/{mask_phone(phone)}]"
    try:
        lr = login(phone, password)
    except urllib.error.HTTPError as e:
        return {"phone": phone, "ok": False, "error": f"登录 HTTP {e.code}"}
    except Exception as e:
        return {"phone": phone, "ok": False, "error": f"登录异常 {type(e).__name__}: {e}"}

    if int(lr.get("status") or 0) != 1 or not lr.get("token"):
        return {"phone": phone, "ok": False, "error": f"登录失败: {lr.get('msg') or lr.get('status')}"}

    token = lr["token"]
    try:
        clock = _request("GET", "/api/clock", token)  # 只读
        task = _request("GET", "/api/task", token)    # 只读
        wxtask = _request("GET", "/api/wxtask", token)  # 只读
    except Exception as e:
        return {"phone": phone, "ok": False, "error": f"状态查询异常: {type(e).__name__}: {e}"}

    if int(clock.get("status") or 0) != 1:
        return {"phone": phone, "ok": False, "error": f"/api/clock: {clock.get('msg')}"}

    # 前端口径：has_signed 缺省时 can_clock==0 也视为已签
    before_signed = bool(clock.get("has_signed")) or int(clock.get("can_clock") or 0) == 0
    before_count = int(clock.get("clock_count") or 0)
    sign_action = "already"
    sign_msg = ""
    need_sign = not before_signed
    if need_sign and AUTO_SIGN:
        try:
            sr = do_clock(token)
            sign_msg = str(sr.get("msg") or "")
            if int(sr.get("status") or 0) == 1:
                after = _request("GET", "/api/clock", token)
                if int(after.get("status") or 0) == 1:
                    clock = after
                after_signed = bool(clock.get("has_signed"))
                after_count = int(clock.get("clock_count") or 0)
                if after_signed and after_count > before_count:
                    sign_action = "success"
                    log(f"{tag} 未签到 → 执行签到成功: {sign_msg} | "
                        f"累计 {before_count}→{after_count}天 今日奖励{clock.get('daily_bonus')}", ok=True)
                else:
                    sign_action = "unverified"
                    log(f"{tag} 签到接口受理({sign_msg})，但复查未确认到账: "
                        f"has_signed={after_signed} 累计 {before_count}→{after_count}天")
            else:
                sign_action = "failed"
                log(f"{tag} 签到失败: {sign_msg or sr.get('status')}")
        except Exception as e:
            sign_action = "error"
            log(f"{tag} 签到异常: {type(e).__name__}: {e}")
    elif need_sign:
        log(f"{tag} 未签到，但 JIUPXL_NO_SIGN=1 已关闭自动签到")

    user = clock.get("user") or lr.get("user") or {}
    levels = task.get("task_level") or []
    claimable = [
        {"title": t.get("title"), "money_num": t.get("money_num")}
        for t in levels if int(t.get("can_receive") or 0) == 1
    ]
    rec = {
        "phone": phone,
        "ok": True,
        "uid": user.get("id"),
        "invite_id": user.get("invite_id"),
        "sign_action": sign_action,
        "sign_msg": sign_msg,
        "has_signed": bool(clock.get("has_signed")),
        "can_clock": int(clock.get("can_clock") or 0),
        "clock_count": clock.get("clock_count"),
        "clock_days": user.get("clock_days"),
        "last_check_in_date": clock.get("last_check_in_date"),
        "daily_bonus": clock.get("daily_bonus"),
        "bonus_total": clock.get("bonus_total"),
        "checkin_15_eligible": int(clock.get("checkin_15_reward_eligible") or 0),
        "checkin_30_eligible": int(clock.get("checkin_30_reward_eligible") or 0),
        "direct_num": task.get("direct_num"),
        "sum_total": task.get("sum_total"),
        "finished_task_cnt": len(task.get("finshed_task") or []),
        "claimable_tasks": claimable,
        "wxtask_today": wxtask.get("today_task"),
    }

    sign_txt = ("已签到（本次已签）" if sign_action == "success"
                else "已签到" if rec["has_signed"]
                else f"未签到（can_clock={rec['can_clock']}）")
    log(f"{tag} UID={rec['uid']} 邀请人={rec['invite_id']} | 签到: {sign_txt} "
        f"累计{rec['clock_count']}天/连续{rec['clock_days']}天 最近{rec['last_check_in_date']} "
        f"今日奖励{rec['daily_bonus']}", ok=True)
    if claimable:
        desc = "、".join(f"{x['title']}({x['money_num']})" for x in claimable)
        log(f"{tag} 团队任务可领: {desc}")
    else:
        log(f"{tag} 团队任务可领: 无 | 直推{rec['direct_num']} 完成{rec['finished_task_cnt']}项")
    if rec["checkin_15_eligible"] or rec["checkin_30_eligible"]:
        log(f"{tag} 里程碑奖励资格: 15天={rec['checkin_15_eligible']} 30天={rec['checkin_30_eligible']}")
    if rec["wxtask_today"]:
        log(f"{tag} 微信任务: {str(rec['wxtask_today'])[:120]}")
    return rec


def push_summary(lines):
    if not QYWX_KEY:
        return
    content = "\n".join(lines)
    payload = json.dumps({"msgtype": "markdown", "markdown": {"content": content}}).encode()
    req = urllib.request.Request(
        f"https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key={QYWX_KEY}",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            resp.read()
        log("企微汇总已推送")
    except Exception as e:
        log(f"企微推送失败: {e}")


def main():
    accounts = load_accounts()
    if not accounts:
        return
    if DRY_RUN:
        log(f"DRY_RUN: 将巡检 {len(accounts)} 个账号（账号间随机间隔 {MIN_DELAY}~{MAX_DELAY}s），"
            f"GET /api/clock /api/task /api/wxtask + "
            f"{'未签到则 POST /api/clock_today 签到' if AUTO_SIGN else '关闭自动签到'}")
        return
    log(f"🚀 Ai短剧优选签到巡检 | 账号{len(accounts)}个 | 间隔{MIN_DELAY}~{MAX_DELAY}s | "
        f"{'未签到则自动签到' if AUTO_SIGN else '仅只读巡检'} | 不领奖/不改上级")
    results = []
    for idx, acc in enumerate(accounts, 1):
        if idx > 1:
            d = random.uniform(min(MIN_DELAY, MAX_DELAY), max(MIN_DELAY, MAX_DELAY))
            log(f"⏱ 随机间隔 {d:.1f}s 后切换下一账号 ...")
            time.sleep(d)
        try:
            results.append(inspect_one(idx, acc))
        except Exception as e:
            results.append({"phone": acc["phone"], "ok": False, "error": str(e)})

    ok = [r for r in results if r.get("ok")]
    bad = [r for r in results if not r.get("ok")]
    unsigned = [r for r in ok if not r["has_signed"]]
    signed_new = [r for r in ok if r["sign_action"] == "success"]
    sign_problems = [r for r in ok if r["sign_action"] in ("failed", "unverified", "error")]
    claimable = [(r, t) for r in ok for t in r["claimable_tasks"]]
    log(f"📊 汇总: 共{len(results)} | 成功{len(ok)} | 失败{len(bad)} | "
        f"本次签到成功{len(signed_new)} | 签到异常{len(sign_problems)} | "
        f"仍未签到{len(unsigned)} | 团队任务可领{len(claimable)}项", ok=True)
    for r in bad:
        log(f"    ❌ {mask_phone(r['phone'])}: {r['error']}")
    for r in sign_problems:
        log(f"    ⚠️ 签到异常: {mask_phone(r['phone'])} (UID={r['uid']}) {r['sign_action']} {r['sign_msg']}")
    for r in unsigned:
        log(f"    📌 未签到: {mask_phone(r['phone'])} (UID={r['uid']})")

    wx_lines = [f"## Ai短剧优选签到巡检 {datetime.datetime.now():%m-%d %H:%M}",
                f"共{len(results)}个账号 | 成功{len(ok)} | 失败{len(bad)} | "
                f"本次签到成功{len(signed_new)} | 仍未签到{len(unsigned)} | "
                f"可领团队任务{len(claimable)}项"]
    for r in ok:
        wx_lines.append(f"- {mask_phone(r['phone'])} (UID={r['uid']}): "
                        f"{'已签到' if r['has_signed'] else '未签到'}"
                        f"{'(本次)' if r['sign_action'] == 'success' else ''} / "
                        f"累计{r['clock_count']}天 / 可领{len(r['claimable_tasks'])}项")
    push_summary(wx_lines)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n已中断")
        sys.exit(130)


# 当前脚本来自于 http://script.345yun.cn 脚本库下载！
# 当前脚本来自于 http://2.345yun.cn 脚本库下载！
# 当前脚本来自于 http://2.345yun.cc 脚本库下载！
# 脚本库官方QQ群1群: 429274456
# 脚本库官方QQ群2群: 1077801222
# 脚本库官方QQ群3群: 433030897
# 脚本库中的所有脚本文件均来自热心网友上传和互联网收集。
# 脚本库仅提供文件上传和下载服务，不提供脚本文件的审核。
# 您在使用脚本库下载的脚本时自行检查判断风险。
# 所涉及到的 账号安全、数据泄露、设备故障、软件违规封禁、财产损失等问题及法律风险，与脚本库无关！均由开发者、上传者、使用者自行承担。