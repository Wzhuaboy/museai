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
黄果短剧果币收割脚本 —— 呆呆面板 / 青龙 通用

═══════════════════════════════════════════════════════════════════
 声明
═══════════════════════════════════════════════════════════════════

  本脚本仅供学习参考，使用者应自行确保其使用行为符合所在国家或
  地区的法律法规，以及相关平台的服务条款。因使用、修改或分发本
  脚本所产生的一切后果，由使用者自行承担，作者不承担任何直接或
  间接责任。

═══════════════════════════════════════════════════════════════════
 用前必读
═══════════════════════════════════════════════════════════════════

配置方式（三选一，优先级从高到低）：

  1) 环境变量
     HG_INITDATA    必填，Telegram initData 整串
                    多账号用「换行」或「|」或「;;;」分隔
                    ⚠️ 绝对不能用 & —— initData 自身就含 &，会被切碎

     HG_TICK        选填，单拍上报秒数，默认 600
     HG_INTERVAL    选填，拍间隔秒数，默认 8
     HG_TARGET      选填，目标果币数，默认 0 = 用阶梯总和
     HG_MODE        选填，full / sign / watch / info

  2) 同目录 config.json（参考 config.example.json）

  3) 直接填本文件下方 ACCOUNTS 并把 HARDCODE_ONLY 改成 True

获取 initData：
  Telegram 打开小程序 → 抓包工具 → POST /h5wallet.php?action=info
  → 复制请求体里 initData 的整串值（不要带外层引号）

═══════════════════════════════════════════════════════════════════
 功能
═══════════════════════════════════════════════════════════════════

  签到     h5wallet.php?action=sign
  观看     h5wallet.php?action=watch
  播报     h5wallet.php?action=info

  观看阶梯：10 分钟 +5 / 30 分钟 +15 / 60 分钟 +20，合计 40
  签到阶梯：连签 20/30/40/50/60/80/100，周封顶 380，断签归零

═══════════════════════════════════════════════════════════════════
 使用
═══════════════════════════════════════════════════════════════════

  python3 hg_watch_dumb.py            # 签到 + 观看

依赖：pip3 install requests
"""

# ╔══════════════════════════════════════════════════════════════════════════╗
# ║                                                                          ║
# ║                         ★★★  我 的 邀 请 码  ★★★                         ║
# ║                                                                          ║
# ╠══════════════════════════════════════════════════════════════════════════╣
# ║                                                                          ║
# ║                https://t.me/hgdjaibot?startapp=i2222LSBA                 ║
# ║                                                                          ║
# ╚══════════════════════════════════════════════════════════════════════════╝

INVITE_LINK = "https://t.me/hgdjaibot?startapp=i2222LSBA"


ACCOUNTS = [
    # {"initData": "user=...&auth_date=...&hash=..."},
]

HARDCODE_ONLY = False


import os
import sys
import json
import time
import random
import datetime
import traceback

try:
    import requests
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry
except ImportError:
    print("缺少 requests 库，正在安装...")
    os.system("pip3 install requests -q")
    import requests
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry


# ═══════════════════════════════════════════════════════════════════
# 通知（青龙自带，缺失时降级 print）
# ═══════════════════════════════════════════════════════════════════

try:
    from notify import send as notify_send
except Exception:
    notify_send = None


def push(title: str, content: str):
    print(f"\n{title}\n{content}")
    if not notify_send:
        return
    try:
        notify_send(title, content)
    except SystemExit:
        print("[通知] 未配置推送渠道，已跳过")
    except Exception as e:
        msg = str(e)
        if "400" in msg or "推送渠道" in msg or "还没有" in msg:
            print("[通知] 未配置推送渠道，已跳过")
        else:
            print(f"[通知] 发送失败: {msg}（不影响业务结果）")


# ═══════════════════════════════════════════════════════════════════
# 常量
# ═══════════════════════════════════════════════════════════════════

BASE = "https://hg.huangguobot.net"
INDEX_REF = BASE + "/index.49a06a323ca0.html"

# ═══════════════════════════════════════════════════════════════════
# UA 池
# ═══════════════════════════════════════════════════════════════════
# 服务端只校验 initData 的签名，UA 只影响 CDN（Cloudflare）放行。
# 这里准备一组常见 Telegram 客户端 UA，每次请求随机挑一个，
# 避免固定单一机型特征。
#
# 想固定某一个：把 UA_POOL 里只留一条，或设环境变量 HG_UA 指定整串。
# ═══════════════════════════════════════════════════════════════════

UA_POOL = [
    # Android · Samsung
    ("Mozilla/5.0 (Linux; Android 14; SM-S918B) AppleWebKit/537.36 (KHTML, like Gecko) "
     "Chrome/131.0.6778.135 Mobile Safari/537.36 "
     "Telegram-Android/11.2.3 (Samsung SM-S918B; Android 14; SDK 34; HIGH)"),
    # Android · Google Pixel
    ("Mozilla/5.0 (Linux; Android 15; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) "
     "Chrome/132.0.6834.163 Mobile Safari/537.36 "
     "Telegram-Android/11.5.1 (Google Pixel 8; Android 15; SDK 35; HIGH)"),
    # Android · OnePlus
    ("Mozilla/5.0 (Linux; Android 14; CPH2581) AppleWebKit/537.36 (KHTML, like Gecko) "
     "Chrome/130.0.6723.102 Mobile Safari/537.36 "
     "Telegram-Android/11.4.2 (OnePlus CPH2581; Android 14; SDK 34; HIGH)"),
    # Android · 小米
    ("Mozilla/5.0 (Linux; Android 15; 23127PN0CG) AppleWebKit/537.36 (KHTML, like Gecko) "
     "Chrome/133.0.6943.79 Mobile Safari/537.36 "
     "Telegram-Android/11.6.0 (Xiaomi 23127PN0CG; Android 15; SDK 35; HIGH)"),
    # iOS · iPhone
    ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_2 like Mac OS X) AppleWebKit/605.1.15 "
     "(KHTML, like Gecko) Mobile/15E148 Telegram-iOS/11.5.3"),
    # Android · Honor
    ("Mozilla/5.0 (Linux; Android 14; BVL-N49) AppleWebKit/537.36 (KHTML, like Gecko) "
     "Chrome/129.0.6668.100 Mobile Safari/537.36 "
     "Telegram-Android/11.3.0 (HONOR BVL-N49; Android 14; SDK 34; HIGH)"),
]

# 环境变量 HG_UA 可覆盖池（传一整条 UA 字符串）
UA = os.getenv("HG_UA", "").strip() or random.choice(UA_POOL)

DEFAULT_TICK = 600
DEFAULT_INTERVAL = 8
MAX_MINUTES = 60
FALLBACK_LADDER = [(10, 5), (30, 15), (60, 20)]


# ═══════════════════════════════════════════════════════════════════
# 环境变量读取（兼容呆呆面板 / 青龙 / 全角字符）
# ═══════════════════════════════════════════════════════════════════

def normalize(s: str) -> str:
    if not s:
        return s
    out = []
    for ch in s:
        code = ord(ch)
        if code == 0x3000:
            code = 32
        elif 0xFF01 <= code <= 0xFF5E:
            code -= 0xFEE0
        out.append(chr(code))
    return "".join(out)


def env(key: str, default: str = "") -> str:
    for c in (key, f"DAIDAI_{key}", f"Dumb_{key}", f"DUMB_{key}", f"QL_{key}"):
        v = os.getenv(c)
        if v and v.strip():
            return normalize(v).strip()
    target = key.upper().replace("_", "")
    for k, v in os.environ.items():
        if not v or not v.strip():
            continue
        kk = normalize(k).upper().replace("_", "")
        if kk == target or kk.endswith(target):
            return normalize(v).strip()
    return default


def env_list_from_raw(raw: str) -> list:
    """
    多账号分隔。
    ⚠️ 不能用 '&' —— initData 自身就含 user=...&auth_date=...&hash=...
    """
    for sep in ("\r\n", "\n", ";;;", "|"):
        raw = raw.replace(sep, "\x00")
    return [x.strip().replace("\x00", "") for x in raw.split("\x00") if x.strip()]


def env_list(key: str) -> list:
    raw = env(key)
    return env_list_from_raw(raw) if raw else []


# ═══════════════════════════════════════════════════════════════════
# 配置文件
# ═══════════════════════════════════════════════════════════════════

def load_config_file() -> dict:
    paths = []
    try:
        paths.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json"))
    except Exception:
        pass
    paths += [
        "/app/Dumb-Panel/scripts/config.json",
        "/app/Dumb-Panel/scripts/hg_config.json",
        "/ql/scripts/config.json",
        "/ql/scripts/hg_config.json",
        "/ql/data/config/config.json",
        "config.json",
        "./config.json",
    ]
    for p in paths:
        if not os.path.isfile(p):
            continue
        try:
            with open(p, "r", encoding="utf-8-sig") as f:
                cfg = json.load(f)
            print(f"[配置] 已从配置文件读取: {p}")
            return cfg if isinstance(cfg, dict) else {}
        except Exception as e:
            print(f"[配置] 读取 {p} 失败: {e}")
    return {}


def collect_accounts() -> tuple:
    hard = []
    for a in (ACCOUNTS if isinstance(ACCOUNTS, list) else []):
        if isinstance(a, dict):
            v = str(a.get("initData") or "").strip()
            if v:
                hard.append(v)

    if HARDCODE_ONLY:
        if hard:
            print("[配置] HARDCODE_ONLY=True，仅使用脚本内 ACCOUNTS")
            return hard, DEFAULT_TICK, DEFAULT_INTERVAL, 0, "full", "脚本硬编码"
        print("[配置] HARDCODE_ONLY=True 但 ACCOUNTS 为空，回退到其他来源")

    datas = env_list("HG_INITDATA")
    tick = int(env("HG_TICK", "0") or 0) or DEFAULT_TICK
    interval = int(env("HG_INTERVAL", "0") or 0) or DEFAULT_INTERVAL
    target = int(env("HG_TARGET", "0") or 0)
    mode = (env("HG_MODE", "") or "full").lower()

    if datas:
        return datas, tick, interval, target, mode, "环境变量"

    if hard:
        print(f"[配置] 使用脚本内 ACCOUNTS（{len(hard)} 个账号）")
        return hard, tick, interval, target, mode, "脚本硬编码"

    cfg = load_config_file()
    if cfg:
        d = cfg.get("initData") or cfg.get("HG_INITDATA") or cfg.get("INITDATA") or ""
        if isinstance(d, str) and d.strip():
            datas = env_list_from_raw(d)
        elif isinstance(d, list):
            datas = [str(x).strip() for x in d if str(x).strip()]
        accs = cfg.get("accounts") or cfg.get("ACCOUNTS") or []
        if isinstance(accs, list) and accs:
            at = []
            for a in accs:
                if isinstance(a, dict):
                    v = a.get("initData") or a.get("HG_INITDATA") or ""
                    if v:
                        at.append(str(v).strip())
            if at:
                datas = at
        tick = int(cfg.get("tick") or tick)
        interval = int(cfg.get("interval") or interval)
        target = int(cfg.get("target") or target)
        mode = str(cfg.get("mode") or mode).lower()
        return datas, tick, interval, target, mode, "config.json"

    return datas, tick, interval, target, mode, "环境变量"


def diag_env():
    print("=" * 60)
    print("【环境诊断】")
    print(f"  Python      : {sys.version.split()[0]}")
    print(f"  脚本路径    : {os.path.abspath(__file__)}")
    print(f"  工作目录    : {os.getcwd()}")

    sp = os.path.abspath(__file__)
    if "Dumb-Panel" in sp:
        panel = "呆呆面板 Dumb-Panel"
    elif "/ql/" in sp:
        panel = "青龙 Qinglong"
    else:
        panel = "未知/本地"
    print(f"  面板类型    : {panel}")

    print("  进程内相关变量：")
    found = False
    for k, v in sorted(os.environ.items()):
        ku = k.upper()
        if any(x in ku for x in ("HG_", "INITDATA", "DAIDAI", "DUMB")):
            shown = v if len(v) <= 24 else v[:10] + "..." + v[-6:]
            print(f"    {k} = {shown}")
            found = True
    if not found:
        print("    ❗ 没有任何 HG_ 相关变量进入脚本进程")
        print()
        print("  ✅ 两个办法：")
        print("     办法1  环境变量名用 DAIDAI_HG_INITDATA")
        cfgp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
        print("     办法2（推荐）同目录建 config.json：")
        print(f"            {cfgp}")
        print('            内容：{"initData":"user=...&auth_date=...&hash=..."}')
    print("=" * 60)


# ═══════════════════════════════════════════════════════════════════
# HTTP
# ═══════════════════════════════════════════════════════════════════

def build_session() -> requests.Session:
    s = requests.Session()
    retry = Retry(
        total=2,
        backoff_factor=1.2,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=frozenset(["GET", "POST"]),
    )
    adapter = HTTPAdapter(max_retries=retry, pool_connections=2, pool_maxsize=2)
    s.mount("https://", adapter)
    s.mount("http://", adapter)
    return s


def headers() -> dict:
    return {
        "User-Agent": UA,
        "Accept": "application/json",
        "Accept-Encoding": "gzip, deflate",
        "Content-Type": "application/json",
        "Origin": BASE,
        "Referer": INDEX_REF,
        "X-Requested-With": "org.telegram.messenger",
    }


def api(s, action: str, payload: dict = None) -> tuple:
    body = {}
    if payload:
        body.update({k: v for k, v in payload.items() if k != "initData"})
        if "initData" in payload:
            body["initData"] = payload["initData"]
    try:
        r = s.post(
            f"{BASE}/h5wallet.php?action={action}",
            headers=headers(),
            data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
            timeout=25,
        )
        j = r.json()
    except Exception as e:
        return False, f"请求异常: {type(e).__name__}"
    if r.status_code != 200 or (isinstance(j, dict) and j.get("error")):
        if isinstance(j, dict):
            code = (j.get("error") or {}).get("code") or f"HTTP_{r.status_code}"
        else:
            code = f"HTTP_{r.status_code}"
        return False, code
    return True, (j.get("data") or {})


# ═══════════════════════════════════════════════════════════════════
# 业务
# ═══════════════════════════════════════════════════════════════════

def do_info(s, init_data):
    ok, d = api(s, "info", {"initData": init_data})
    return (d, "") if ok else (None, d)


def fmt_watch(w) -> str:
    sec = int(w.get("sec") or 0)
    return f"{w.get('min', 0)}分({sec}秒) {w.get('coins', 0)}/{w.get('cap', 0)}"


def next_tier(w) -> str:
    ladder = w.get("ladder") or [{"need": n, "coins": c, "got": 0} for n, c in FALLBACK_LADDER]
    cur_min = int(w.get("min") or 0)
    for step in ladder:
        if not step.get("got"):
            left = max(0, int(step["need"]) - cur_min)
            return f"下一档 {step['need']}分(+{step['coins']}) 还差 {left} 分"
    return "阶梯已满"


def do_sign(s, init_data) -> str:
    ok, d = api(s, "sign", {"initData": init_data})
    if ok:
        return f"签到成功 +{d.get('reward', 0)} 果币（连签 {d.get('streak', '?')} 天，余额 {d.get('coins', '?')}）"
    if "ALREADY_SIGNED" in str(d):
        return "今天已签到（幂等）"
    return f"签到失败 -> {d}"


def do_watch(s, init_data, tick, interval, target) -> str:
    ok, d = api(s, "info", {"initData": init_data})
    if not ok:
        return f"取状态失败 -> {d}"

    w = d.get("watch") or {}
    cap = int(w.get("cap") or 55)
    ladder = w.get("ladder") or [{"need": n, "coins": c, "got": 0} for n, c in FALLBACK_LADDER]

    # 真实上限 = 阶梯总和（cap 标 55，但三档只合计 40，多出来的永远拿不到）
    ladder_max = sum(int(x.get("coins") or 0) for x in ladder)
    goal = target or ladder_max
    cur = int(w.get("coins") or 0)

    if cur >= goal or (ladder and all(int(x.get("got") or 0) for x in ladder)):
        done = len([x for x in ladder if x.get("got")])
        return (f"观看已达上限 {cur}/{goal}（阶梯 {done}/{len(ladder)} 全满，"
                f"cap 标 {cap} 但阶梯只配到 {ladder_max}）")

    print(f"  起始：{fmt_watch(w)}  阶梯上限 {ladder_max}  {next_tier(w)}", flush=True)
    t0 = time.time()
    base = int(w.get("sec") or 0)
    last_coins = cur
    fails = 0
    last_print = 0
    gained = 0

    while True:
        if time.time() - t0 > MAX_MINUTES * 60:
            return f"硬超时 {MAX_MINUTES} 分钟，当前 {fmt_watch(w)}，本次共获 {gained} 果币"

        ok, d = api(s, "watch", {"initData": init_data, "sec": tick})
        if not ok:
            if "NEED_TG_AUTH" in str(d):
                return f"initData 失效 -> {d}"
            fails += 1
            if fails > 8:
                return f"连续失败 8 次 -> {d}（当前 {fmt_watch(w)}）"
            time.sleep(min(60, interval * (1 + fails)))
            continue
        fails = 0

        w = d.get("watch")
        if not w:
            time.sleep(interval)
            continue

        coins = int(w.get("coins") or 0)
        if coins > last_coins:
            delta = coins - last_coins
            gained += delta
            aw = d.get("awarded") or []
            titles = "、".join(a.get("title", "") for a in aw) if aw else ""
            print(f"  >>> 升档 +{delta} 果币 {titles}", flush=True)
            last_coins = coins

        lad = w.get("ladder") or []
        if lad and all(int(x.get("got") or 0) for x in lad):
            el = int(time.time() - t0)
            return f"阶梯全满 {coins}/{ladder_max}，本次共获 {gained} 果币（用时 {el // 60} 分 {el % 60} 秒）"

        el = int(time.time() - t0)
        if el - last_print >= 60:
            speed = (int(w.get("sec") or 0) - base) / el if el else 0
            print(f"  [{el // 60:>2}m{el % 60:02d}s] {fmt_watch(w)} 速度={speed:.2f}x  {next_tier(w)}", flush=True)
            last_print = el

        if coins >= goal:
            return f"达到目标 {coins}/{goal}，本次共获 {gained} 果币（用时 {el // 60} 分 {el % 60} 秒）"

        time.sleep(interval + random.uniform(0, 1.5))


def run_one(idx: int, init_data: str, tick: int, interval: int, target: int, mode: str) -> str:
    tag = f"[账号{idx}]"
    s = build_session()

    d, err = do_info(s, init_data)
    if d is None:
        return (f"{tag} ❌ 身份校验失败 -> {err}\n"
                f"{tag} 提示：initData 已失效，重新抓包替换")

    lines = [
        f"{tag} 身份校验通过 | 果币 {d.get('coins')} | USDT {d.get('usdt')} | "
        f"签到 {d.get('sign', {}).get('streak', 0)} 天 | 券 {d.get('pay', {}).get('vouchers', 0)} 张"
    ]

    if mode in ("full", "sign"):
        lines.append(f"{tag} {do_sign(s, init_data)}")

    if mode in ("full", "watch"):
        lines.append(f"{tag} {do_watch(s, init_data, tick, interval, target)}")

    d2, _ = do_info(s, init_data)
    if d2:
        w = d2.get("watch") or {}
        sg = d2.get("sign") or {}
        lines.append(
            f"{tag} 结束状态 | 果币 {d2.get('coins')} | 观看 {fmt_watch(w)} | "
            f"签到 {sg.get('streak', 0)} 天 {('已签' if sg.get('signed') else '待签')} | "
            f"券 {d2.get('pay', {}).get('vouchers', 0)} 张"
        )
    return "\n".join(lines)


# ═══════════════════════════════════════════════════════════════════
# main
# ═══════════════════════════════════════════════════════════════════

def main():
    datas, tick, interval, target, mode, src = collect_accounts()

    if not datas:
        diag_env()
        cfgp = os.path.join(os.path.dirname(os.path.abspath(__file__)), "config.json")
        push(
            "黄果短剧 ❌ 配置错误",
            "未读到 initData。任选其一：\n\n"
            "A【推荐】同目录建 config.json：\n"
            '   {"initData":"user=...&auth_date=...&hash=..."}\n'
            f"   路径：{cfgp}\n\n"
            "B 环境变量 DAIDAI_HG_INITDATA = 整串值\n\n"
            "抓取：Telegram 打开小程序 → 抓 POST /h5wallet.php?action=info\n"
            "     → 复制请求体 initData 整串",
        )
        return

    print("=" * 56)
    print(f"黄果短剧果币收割  账号数 {len(datas)}  来源={src}  模式={mode}")
    print(f"拍间隔 {interval}s  单拍 {tick}s  目标 {target or '阶梯总和'}")
    print(f"执行时间 {datetime.datetime.now():%Y-%m-%d %H:%M:%S}")
    print("=" * 56)

    results = []
    for i, init_data in enumerate(datas, 1):
        try:
            msg = run_one(i, init_data, tick, interval, target, mode)
        except Exception:
            msg = f"[账号{i}] 💥 异常\n{traceback.format_exc()}"
        print(msg)
        results.append(msg)
        if i < len(datas):
            time.sleep(random.uniform(5, 12))

    ok_cnt = sum(1 for m in results if "❌" not in m and "💥" not in m)
    head = "成功" if ok_cnt == len(results) else ("部分成功" if ok_cnt else "失败")

    body = "\n\n".join(results)
    if INVITE_LINK:
        body += f"\n\n{INVITE_LINK}"

    push(f"黄果短剧果币收割 {head} {ok_cnt}/{len(results)}", body)


if __name__ == "__main__":
    main()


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