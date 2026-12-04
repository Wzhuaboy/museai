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
注册地址：https://aiworld.start0699.top#/register?inviter=9SER2SBH
======================================================================
 AI世界 青龙脚本（Python 版）
 依赖：requests（青龙面板自带即可，无需额外安装）

 任务（由 AIW_TASK 指定，默认 daily）：
   daily  每日任务  -> 协议上报刷满当日看广告次数（每次 +0.5 算力），
                       全部看完后自动收取 XQ（需已实名）
   server 领取服务器 -> 收取已质押服务器的产出
   assets 查询资产  -> 读取算力 / XQ / 金币 / 实名状态

 环境变量：
   AIW                必填  账号，格式 手机号----密码（中间 4 个短横线）
                            多账号用 & 或换行分隔
   AIW_CONCURRENCY    选填  并发数，默认 2
   AIW_DELAY_MIN      选填  看广告间隔下限（秒），默认 5
   AIW_DELAY_MAX      选填  看广告间隔上限（秒），默认 30
======================================================================
注册地址：https://aiworld.start0699.top#/register?inviter=9SER2SBH

"""

import os
import re
import sys
import json
import time
import random
import hashlib
import threading

try:
    import requests
except ImportError:
    print("缺少 requests 依赖，请在青龙面板的依赖管理里安装 requests")
    sys.exit(1)

# ======================================================================
#  ★★★★★ 账号密码就填在下面这一行 ★★★★★
#    格式：手机号----密码（中间是 4 个短横线），多账号用 & 或换行分隔
#    例：   AIW_ACCOUNTS_RAW = '账号----密码&账号----密码'
#    说明：青龙面板「环境变量」里配了 AIW 的话，这里可以留空（环境变量优先）
# ======================================================================
AIW_ACCOUNTS_RAW = ''

# ======================================================================
#  固定参数（一般不用改）
# ======================================================================
BASE = "https://aiworld.start0699.top/api"
AWARD_URL = "https://callback.turbo.top/api/sdk/reward/v2/self/48776801"
APP_VER = "1.0.5"
UA = "Dalvik/2.1.0 (Linux; U; Android 9; 25102RKBEC Build/PQ3A.190705.09211140)"
TIMEOUT = 20
DAILY_TASK = "daily_task"

# ======================================================================
#  环境变量（统一收敛进 CFG）
# ======================================================================
def env(key, default=""):
    v = os.environ.get(key)
    if v is None or str(v).strip() == "":
        return default
    return str(v).strip()

def env_int(key, default):
    try:
        return int(str(env(key, str(default))).strip())
    except Exception:
        return default

def _channels():
    raw = env("AIW_CHANNELS", "8,28,29").replace("，", ",")
    out = []
    for part in raw.split(","):
        part = part.strip()
        if part.isdigit():
            n = int(part)
            if n not in out:
                out.append(n)
    return out or [8, 28, 29]

CFG = {
    "accounts_raw": env("AIW") or env("AIWORLD") or AIW_ACCOUNTS_RAW,
    "concurrency": max(1, min(20, env_int("AIW_CONCURRENCY", 2))),
    "delay_min": max(1, env_int("AIW_DELAY_MIN", 5)),
    "delay_max": max(1, env_int("AIW_DELAY_MAX", 30)),
    "channels": _channels(),
    "proxy_api": env("AIW_PROXY_API", ""),
    "task": (env("AIW_TASK", "daily") or "daily").lower(),
}
if CFG["delay_max"] < CFG["delay_min"]:
    CFG["delay_min"], CFG["delay_max"] = CFG["delay_max"], CFG["delay_min"]

# ======================================================================
#  日志
# ======================================================================
LOG_BUFFER = []
_LOG_LOCK = threading.Lock()

def ts():
    return time.strftime("%H:%M:%S")

def log(msg, idx=None):
    prefix = "[%s] " % ts()
    if idx:
        prefix += "[%s] " % idx
    line = prefix + str(msg)
    with _LOG_LOCK:
        LOG_BUFFER.append(line)
        if len(LOG_BUFFER) > 800:
            del LOG_BUFFER[0]
    print(line)

# ======================================================================
#  工具
# ======================================================================
def md5_hex(s):
    return hashlib.md5(str(s).encode("utf-8")).hexdigest()

def build_device_id(account):
    """每个账号各自固定一个设备号（16 位小写 hex），与 AutoJs 版一致"""
    return md5_hex("aiworld:" + str(account))[:16]

def mask(account):
    a = str(account or "")
    if len(a) <= 7:
        return a
    return a[:3] + "****" + a[-4:]

def num(v, n=2):
    try:
        return ("%." + str(n) + "f") % float(v)
    except Exception:
        return "0"

def random_delay_sec():
    lo, hi = CFG["delay_min"], CFG["delay_max"]
    return random.randint(lo, hi)

def parse_accounts(raw):
    """账号格式：手机号----密码（4 个短横线），多账号 & 或换行分隔"""
    out = []
    raw = str(raw or "").replace("\r", "")
    for part in re.split(r"[\n&]+", raw):
        part = part.strip()
        if not part:
            continue
        if "----" in part:
            acc, pwd = part.split("----", 1)
            acc, pwd = acc.strip(), pwd.strip()
            if acc and pwd:
                out.append((acc, pwd))
    return out

# ======================================================================
#  代理
# ======================================================================
def fetch_proxy():
    api = CFG.get("proxy_api") or ""
    if not api:
        return None
    for i in range(1, 4):
        try:
            r = requests.get(api, timeout=15)
            m = re.search(r"(\d{1,3}(?:\.\d{1,3}){3})\s*[:：]\s*(\d{2,5})", r.text or "")
            if m:
                addr = "http://%s:%s" % (m.group(1), m.group(2))
                return {"http": addr, "https": addr}
        except Exception as e:
            log("代理提取第 %d 次失败：%s" % (i, e))
        time.sleep(1)
    return None

# ======================================================================
#  请求封装（JSON 形态，与 App 抓包一致）
# ======================================================================
def request(session, method, url, json_body=None, token=None, device_id="", proxies=None):
    if url.startswith("http"):
        full = url
    else:
        full = BASE + url
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "Appversion": APP_VER,
        "Deviceid": device_id or "",
        "Accept-Language": "zh-CN",
        "User-Agent": UA,
        "Cache-Control": "no-cache",
    }
    if token:
        headers["Authorization"] = "Bearer " + token
    try:
        resp = session.request(method.upper(), full, json=json_body, headers=headers,
                               timeout=TIMEOUT, proxies=proxies)
        try:
            data = resp.json()
        except Exception:
            data = None
        code = data.get("code") if isinstance(data, dict) else None
        msg = data.get("msg", "") if isinstance(data, dict) else ""
        return {
            "http": resp.status_code,
            "json": data,
            "code": code,
            "msg": msg,
            "ok": resp.status_code == 200 and str(code) == "0",
        }
    except Exception as e:
        return {"http": 0, "json": None, "code": None, "msg": "网络异常：%s" % e, "ok": False}

# ======================================================================
#  协议：登录
# ======================================================================
def login(session, account, password, device_id, proxies=None):
    r = request(session, "POST", "/auth/login", {"account": account, "password": password},
                device_id=device_id, proxies=proxies)
    if not r["json"]:
        log("登录失败：HTTP %s %s" % (r["http"], r["msg"]), None)
        return None
    if str(r["code"]) != "0":
        log("登录失败：code=%s %s" % (r["code"], r["msg"]))
        return None
    data = r["json"].get("data") or {}
    token = data.get("token") or {}
    user = data.get("user") or {}
    if not token.get("access_token"):
        log("登录返回里没有 access_token")
        return None
    return {
        "account": account,
        "token": token.get("access_token"),
        "refresh": token.get("refresh_token", ""),
        "user_sn": user.get("user_sn"),
        "nickname": user.get("nickname", ""),
        "verified": bool(user.get("verified")),
    }

def refresh_token(session, sess, proxies=None):
    if not sess.get("refresh"):
        return False
    r = request(session, "POST", "/auth/refresh", {"refresh_token": sess["refresh"]},
                device_id=sess.get("device_id", ""), proxies=proxies)
    if str(r["code"]) != "0":
        return False
    tk = ((r["json"] or {}).get("data") or {}).get("token") or {}
    if not tk.get("access_token"):
        return False
    sess["token"] = tk["access_token"]
    if tk.get("refresh_token"):
        sess["refresh"] = tk["refresh_token"]
    return True

def get_me(session, sess, device_id, proxies=None):
    r = request(session, "GET", "/auth/me", token=sess["token"], device_id=device_id, proxies=proxies)
    if str(r["code"]) == "0":
        user = ((r["json"] or {}).get("data") or {}).get("user") or {}
        if user.get("user_sn") is not None:
            sess["user_sn"] = user.get("user_sn")
        sess["nickname"] = user.get("nickname", sess.get("nickname", ""))
        sess["verified"] = bool(user.get("verified"))
        sess["suanli"] = user.get("suanli")
        sess["xq"] = user.get("xq_coin")
        return True, r
    return False, r

def ensure_login(session, sess, device_id, proxies=None):
    ok, r = get_me(session, sess, device_id, proxies)
    if ok:
        return True
    if r["http"] == 401:
        if refresh_token(session, sess, proxies):
            ok, r = get_me(session, sess, device_id, proxies)
            if ok:
                return True
    log("登录态校验失败：HTTP %s code=%s %s" % (r["http"], r["code"], r["msg"]))
    return False

# ======================================================================
#  协议：业务
# ======================================================================
def ad_report(session, sess, channel, device_id, proxies=None):
    """单次广告奖励上报（Turbo/AnyThink 客户端自请求接口）"""
    body = {
        "user_custom_data": DAILY_TASK,
        "network_id": channel,
        "device_id": "",
        "user_id": str(sess.get("user_sn") or ""),
        "anythink_reward_fallback": 1,
    }
    return request(session, "POST", AWARD_URL, body, device_id=device_id, proxies=proxies)

def claim_xq(session, sess, device_id, proxies=None, idx=None):
    """收取 XQ（内部判断：已收则跳过；未实名则提示）"""
    r = request(session, "GET", "/suanli", token=sess["token"], device_id=device_id, proxies=proxies)
    if str(r["code"]) != "0":
        log("查询算力失败：%s" % (r["msg"] or ("code=%s" % r["code"])), idx)
        return False
    d = (r["json"] or {}).get("data") or {}
    today = d.get("today") or {}
    if today.get("claimed"):
        log("XQ 今日已收取，跳过", idx)
        return True
    cr = request(session, "POST", "/suanli/claim", {}, token=sess["token"],
                 device_id=device_id, proxies=proxies)
    code = str(cr["code"])
    if code == "0":
        rd = (cr["json"] or {}).get("data") or {}
        sess["xq"] = rd.get("balance")
        log("收取成功 +%s XQ · 余额 %s" % (num(rd.get("amount"), 4), num(rd.get("balance"), 4)), idx)
        return True
    if code == "40056":
        log("收取失败：请先完成实名认证（App 内 我的 -> 实名认证）", idx)
        return False
    if code == "42904":
        log("今日已收取，无需重复", idx)
        return True
    log("收取失败：code=%s %s" % (code, cr["msg"]), idx)
    return False

def task_daily(session, sess, device_id, proxies=None, idx=None):
    """每日任务：刷满看广告次数 -> 看完后收 XQ"""
    r = request(session, "GET", "/daily-tasks", token=sess["token"],
                device_id=device_id, proxies=proxies)
    if str(r["code"]) != "0":
        log("查询每日任务失败：%s" % (r["msg"] or ("code=%s" % r["code"])), idx)
        return False
    d = (r["json"] or {}).get("data") or {}
    done, total = int(d.get("done") or 0), int(d.get("total") or 0)
    can_watch = bool(d.get("can_watch"))
    log("每日任务进度 %s/%s" % (done, total), idx)

    if not sess.get("user_sn"):
        log("缺少 user_sn，无法上报", idx)
        return False

    if done >= total:
        log("今日广告已看完（%s/%s），检查 XQ..." % (done, total), idx)
        claim_xq(session, sess, device_id, proxies, idx)
        return True

    if not can_watch:
        log("服务端标记今日不可再看，跳过", idx)
        return True

    left = total - done
    success = 0
    for i in range(left):
        n = done + i + 1
        ch = random.choice(CFG["channels"])
        rr = ad_report(session, sess, ch, device_id, proxies)
        if rr["http"] != 200:
            time.sleep(1.5)
            ch2 = random.choice(CFG["channels"])
            rr2 = ad_report(session, sess, ch2, device_id, proxies)
            if rr2["http"] == 200:
                rr, ch = rr2, ch2
        if rr["http"] == 200:
            success += 1
            log("看广告上报 %s/%s（渠道 %s）-> +0.5 算力" % (n, total, ch), idx)
        else:
            log("看广告上报 %s 失败：HTTP %s %s" % (n, rr["http"], rr["msg"]), idx)
        if i < left - 1:
            wait = random_delay_sec()
            log("等待 %s 秒（模拟观看节奏）" % wait, idx)
            time.sleep(wait)

    r2 = request(session, "GET", "/daily-tasks", token=sess["token"],
                 device_id=device_id, proxies=proxies)
    watched_all = False
    if str(r2["code"]) == "0":
        d2 = (r2["json"] or {}).get("data") or {}
        log("上报结束，当前进度 %s/%s（本次成功 %s 次）" % (d2.get("done"), d2.get("total"), success), idx)
        watched_all = int(d2.get("done") or 0) >= int(d2.get("total") or 0)

    if watched_all:
        claim_xq(session, sess, device_id, proxies, idx)
    else:
        log("广告未看完，本次不执行收取 XQ", idx)
    return success > 0 or done >= total

def task_server(session, sess, device_id, proxies=None, idx=None):
    g = request(session, "GET", "/servers", token=sess["token"], device_id=device_id, proxies=proxies)
    if str(g["code"]) != "0":
        log("查询服务器失败：%s" % (g["msg"] or ("code=%s" % g["code"])), idx)
        return False
    d = (g["json"] or {}).get("data") or {}
    lst = d.get("list") or []
    if not lst:
        log("当前没有服务器（需先在 App 内质押/购买），跳过", idx)
        return True
    log("服务器 %s 台" % len(lst), idx)
    r = request(session, "POST", "/servers/claim", {}, token=sess["token"],
                device_id=device_id, proxies=proxies)
    if str(r["code"]) == "0":
        rd = (r["json"] or {}).get("data") or {}
        rows = int(rd.get("paid_rows") or 0)
        if rows > 0:
            log("领取服务器产出成功：入账 %s 算力（%s 条）" % (num(rd.get("balance"), 2), rows), idx)
        else:
            log("暂无可收取的产出（%s）" % (r["msg"] or ""), idx)
        return True
    log("领取服务器产出失败：code=%s %s" % (r["code"], r["msg"]), idx)
    return False

def task_assets(session, sess, device_id, proxies=None, idx=None):
    ok, r = get_me(session, sess, device_id, proxies)
    if not ok:
        log("查询资产失败：%s" % (r["msg"] or ("code=%s" % r["code"])), idx)
        return False
    user = ((r["json"] or {}).get("data") or {}).get("user") or {}
    s = request(session, "GET", "/suanli", token=sess["token"], device_id=device_id, proxies=proxies)
    sd = (s["json"] or {}).get("data") or {} if str(s["code"]) == "0" else {}
    today = sd.get("today") or {}
    c = request(session, "GET", "/coins", token=sess["token"], device_id=device_id, proxies=proxies)
    cd = (((c["json"] or {}).get("data") or {}).get("account") or {}) if str(c["code"]) == "0" else {}
    log("账号 %s · %s · uid %s" % (mask(sess.get("account") or user.get("mobile")),
                                   user.get("nickname", "-"), user.get("id", "-")), idx)
    log("算力 %s · XQ %s · 金币 %s" % (num(user.get("suanli"), 2), num(user.get("xq_coin"), 4),
                                       num(cd.get("coin"), 2)), idx)
    log("实名 %s · 今日可收 %s XQ · 已收 %s" % ("已实名" if user.get("verified") else "未实名",
                                                num(today.get("amount"), 4),
                                                "是" if today.get("claimed") else "否"), idx)
    return True

TASK_MAP = {
    "daily": task_daily,
    "server": task_server,
    "assets": task_assets,
}

# ======================================================================
#  单账号执行
# ======================================================================
def run_account(item, idx, total_cnt):
    account, password = item
    tag = "%s/%s" % (idx, total_cnt)
    device_id = build_device_id(account)
    session = requests.Session()
    proxies = fetch_proxy() if CFG.get("proxy_api") else None
    if proxies:
        log("本号绑定代理 %s（整轮不换）" % proxies.get("http"), tag)
    try:
        sess = login(session, account, password, device_id, proxies)
        if not sess:
            return False
        sess["device_id"] = device_id
        if not ensure_login(session, sess, device_id, proxies):
            return False
        log("登录态就绪：%s" % mask(account), tag)
        fn = TASK_MAP.get(CFG["task"], task_daily)
        return bool(fn(session, sess, device_id, proxies, tag))
    except Exception as e:
        log("执行异常：%s" % e, tag)
        return False
    finally:
        try:
            session.close()
        except Exception:
            pass

# ======================================================================
#  并发
# ======================================================================
def run_with_limit(items, limit, worker):
    """游标 + N 条 lane 的并发，单账号异常互不影响"""
    total = len(items)
    results = [False] * total
    cursor = [0]
    lock = threading.Lock()

    def lane():
        while True:
            with lock:
                if cursor[0] >= total:
                    return
                i = cursor[0]
                cursor[0] += 1
            try:
                results[i] = bool(worker(items[i], i + 1, total))
            except Exception as e:
                log("账号异常：%s" % e, i + 1)
                results[i] = False

    threads = [threading.Thread(target=lane) for _ in range(max(1, min(limit, total)))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results

# ======================================================================
#  通知
# ======================================================================
def notify(title, content):
    try:
        from notify import send
        send(title, content)
        return True
    except Exception:
        pass
    try:
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from sendNotify import send
        send(title, content)
        return True
    except Exception:
        return False

# ======================================================================
#  入口
# ======================================================================
def main():
    started = time.time()
    accounts = parse_accounts(CFG["accounts_raw"])
    task_name = {"daily": "每日任务", "server": "领取服务器", "assets": "查询资产"}.get(CFG["task"], CFG["task"])

    if not accounts:
        log("未配置账号：请在青龙「环境变量」里添加 AIW（格式 手机号----密码），")
        log("或直接打开本脚本，在最上方 AIW_ACCOUNTS_RAW 那一行填写。")
        return

    log("AI世界青龙脚本启动 · 任务【%s】· 账号 %s 个 · 并发 %s · 间隔 %s~%ss · 渠道 %s"
        % (task_name, len(accounts), CFG["concurrency"], CFG["delay_min"], CFG["delay_max"],
           ",".join(str(c) for c in CFG["channels"])))
    if CFG.get("proxy_api"):
        log("代理接口已启用")
    else:
        log("未配置代理，直连运行")

    results = run_with_limit(accounts, CFG["concurrency"], run_account)
    ok_cnt = sum(1 for x in results if x)
    fail_cnt = len(results) - ok_cnt
    cost = time.time() - started

    log("本轮结束 · 成功 %s · 失败 %s · 耗时 %.1f 秒" % (ok_cnt, fail_cnt, cost))
    tail = "\n".join(LOG_BUFFER[-20:])
    notify("AI世界 [%s]" % task_name, "成功 %s / 共 %s，耗时 %.0f 秒\n%s"
           % (ok_cnt, len(results), cost, tail))

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        import traceback
        traceback.print_exc()
        log("脚本异常：%s" % e)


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