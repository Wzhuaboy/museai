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

# -*- coding: utf-8 -*-
"""
鱼儿阅读 青龙脚本（分享版）
================================================================
★ 注册入口（先点这个，用微信打开）：
      https://yecrk1229182534.eos.xian-2.cmecloud.cn/index.html?upuid=4866300
  在微信里把它发到「文件传输助手」→ 点开 → 微信会自动授权，


★ 怎么用（三步）
  第 1 步 微信里打开上面的链接一次（手机上点开也行；要在电脑上跑青龙就先在电脑微信里点开一次）
  第 2 步 拿自己的 token：
  第 3 步 青龙面板 → 环境变量 → 新增  YE_TOKEN = 你的token
        青龙 → 脚本管理 → 新建脚本 鱼儿阅读_分享版.py → 粘贴本文件 → 保存
        青龙 → 定时任务 → 命令 task 鱼儿阅读_分享版.py → 定时规则 0 6-23/3 * * *（一天 6 轮）
================================================================
脚本做什么：
  每小时一轮（轮完冷却 1 小时），每轮约 27 篇，每篇 120 币
  每轮：GET /read_task/ggg3 取 iu → 循环 /read_task/apjer（间隔 7~9.5s，带 Referer，jkey 链）
        直到没有 jkey（本轮结束）→ /read_task/finish2 看平台提示
  跑完自动提现：GET /withdrawal 看余额 → POST /withdrawal/submit_withdraw {money,channel:wechat}
        （单笔按 10 元取整；首次提现要去微信里做一次“收款授权”，脚本会打印授权链接）
环境变量：
  YE_TOKEN     你的 token（必填；多号再加 YE_TOKEN2 / YE_TOKEN3 或 YE_TOKENS="a,b"）
  YE_WITHDRAW  1=自动提现（默认 1）  0=不提
  YE_WITHDRAW_MIN  低于这个余额不提（默认 1 元）
  YE_SLEEP_MIN / YE_SLEEP_MAX   每篇间隔（默认 7 / 9.5 秒，别低于 6）
  YE_MAX_ITEMS  单轮最多篇数（默认 40）
  YE_STATE_FILE 状态文件（默认 /ql/data/ye_state.json）
================================================================
"""
import os
import sys
import json
import time
import random
import re
import urllib.parse
import urllib.request
import urllib.error

H5 = "https://h5.ww3k6cr6mi.cn"
TOKEN = (os.getenv("YE_TOKEN") or "").strip()              # ★ 必填：自己的 token（见脚本开头说明）
TOKEN2 = ""                                                     # 多号可再加 YE_TOKEN2 / YE_TOKENS
TOKEN_KEY = (os.getenv("YE_TOKEN_KEY") or "yeauth23").strip()
UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
      "(KHTML, like Gecko) Mobile/15E148 MicroMessenger/8.0.47(0x18002f2f) NetType/WIFI Language/zh_CN")

SLEEP_MIN = float(os.getenv("YE_SLEEP_MIN", "7.0"))
SLEEP_MAX = float(os.getenv("YE_SLEEP_MAX", "9.5"))
MAX_ITEMS = int(os.getenv("YE_MAX_ITEMS", "40"))
WITHDRAW = os.getenv("YE_WITHDRAW", "1") != "0"
WITHDRAW_MIN = float(os.getenv("YE_WITHDRAW_MIN", "1"))


def _state_file():
    p = os.getenv("YE_STATE_FILE", "").strip()
    if p:
        return p
    if os.path.isdir("/ql/data"):
        return "/ql/data/ye_state.json"
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "ye_state.json")


STATE = _state_file()


def log(msg):
    print("[%s] %s" % (time.strftime("%H:%M:%S"), msg), flush=True)


def collect_tokens():
    """所有 token：YE_TOKENS（逗号/换行分隔）→ YE_TOKEN / YE_TOKEN1..9 → 内置 1 个"""
    raw = []
    for k in ["YE_TOKENS"] + ["YE_TOKEN"] + ["YE_TOKEN%d" % i for i in range(1, 10)]:
        v = os.getenv(k, "").strip()
        if v:
            raw.append(v)
    if not raw:
        return [x for x in (TOKEN, TOKEN2) if x]
    out = []
    for v in raw:
        for part in re.split(r"[\s,;]+", v):
            if part and part not in out:
                out.append(part)
    return out


def _headers(ref=None, form=False):
    h = {"User-Agent": UA, TOKEN_KEY: TOKEN, "X-Requested-With": "XMLHttpRequest"}
    if form:
        h["Content-Type"] = "application/x-www-form-urlencoded"
    if ref:
        h["Referer"] = ref
    return h


def api(path, data=None, ref=None, tries=3, wait=5):
    """GET/POST -> dict；失败返回 {}"""
    url = path if path.startswith("http") else H5 + path
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=_headers(ref, form=data is not None))
            txt = urllib.request.urlopen(req, timeout=25).read().decode("utf-8", "replace")
            return json.loads(txt)
        except urllib.error.HTTPError as e:
            log("  请求失败(HTTP %s): %s" % (e.code, path[:48]))
        except Exception as e:
            log("  请求失败: %s (%s)" % (e, path[:48]))
        if i < tries - 1:
            time.sleep(wait)
    return {}


def load_state():
    try:
        with open(STATE, "r", encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except Exception:
        return {}


def save_state(d):
    try:
        with open(STATE, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
    except Exception as e:
        log("状态写入失败: %s" % e)


def get_balance():
    j = api("/lbtxad/index_api")
    u = (j.get("data") or {}).get("user") or {}
    try:
        return float(u.get("money") or 0)
    except Exception:
        return None


def get_user():
    j = api("/lbtxad/index_api")
    return ((j.get("data") or {}).get("user") or {})


def do_round():
    """跑一轮。返回 (成功篇数, 说明)"""
    j = api("/read_task/ggg3")
    jump = j.get("jump") or ""
    m = re.search(r"iu=([^&]+)", jump)
    if not m:
        log("ggg3 未返回 jump: %s" % json.dumps(j, ensure_ascii=False)[:200])
        return 0, "no_jump"
    iu = m.group(1)
    ref = jump.replace("CMECloud", "cmecloud")
    log("本轮 iu=%s" % iu)

    jkey = ""
    ok = 0
    for i in range(1, MAX_ITEMS + 1):
        q = "/read_task/apjer?type=7&iu=%s&pageshow&r=%.6f" % (iu, random.random())
        if jkey:
            q += "&jkey=" + jkey
        d = api(q, ref=ref)
        if not d:
            log("连续请求失败，结束本轮")
            break
        okm = d.get("success_msg") or ""
        err = d.get("error_msg") or ""
        msg = d.get("msg") or ""
        if d.get("jkey"):
            jkey = d["jkey"]
        if okm:
            ok += 1
            log("  %2d | %s" % (i, okm))
        elif err:
            log("  %2d | ! %s" % (i, err[:60]))
            if "时间不足" not in err:
                break
        elif msg:
            log("  %2d | ! %s" % (i, msg[:60]))
            break
        elif d.get("url"):
            log("  本轮已结束（%s）" % str(d.get("url"))[:70])
            break
        if not d.get("jkey"):
            log("  没有 jkey 了 -> 本轮结束/冷却中")
            break
        time.sleep(random.uniform(SLEEP_MIN, SLEEP_MAX))
    return ok, ("ok" if ok else "empty")


def finish_tips(iu=""):
    """拿一句平台提示（本轮结束后的冷却说明）"""
    q = "/read_task/finish2?iu=%s&type=7" % (iu or "iuNDg2NjMwMA2")
    d = api(q)
    tips = ((d.get("data") or {}).get("tips")) or ""
    if tips:
        log("平台提示: %s" % tips)
    return tips


def do_withdraw():
    j = api("/withdrawal")
    info = ((j.get("data") or {}).get("user_info") or {})
    try:
        money = float(info.get("money") or 0)
    except Exception:
        money = 0.0
    log("当前余额 %.2f 元" % money)
    if money < WITHDRAW_MIN:
        log("余额低于 %.2f 元，暂不提现" % WITHDRAW_MIN)
        return False
    body = urllib.parse.urlencode({"money": "%.2f" % money, "channel": "wechat"}).encode()
    r = api("/withdrawal/submit_withdraw", data=body)
    code = str(r.get("code"))
    msg = r.get("msg") or r.get("message") or ""
    if code == "0":
        log("✅ 提现成功: %s（提交 %.2f 元，单笔上限 30 元）" % (msg or "已受理", money))
        return True
    if code == "550":
        cu = (r.get("data") or {}).get("confirm_url") or ""
        log("! 需要微信收款授权（去微信里打开一次即可）: %s" % cu)
        return False
    log("! 提现未成功: code=%s %s" % (code, msg[:60]))
    return False


def show_info():
    st = load_state()
    for tok in collect_tokens():
        globals()["TOKEN"] = tok
        u = get_user()
        acc = ((st.get("accounts") or {}).get(tok[-6:])) or {}
        log("账号 %s (%s) 余额 %s | 今日 %s 轮 | 上次 %s" % (
            u.get("username"), u.get("id"), u.get("money"),
            acc.get("rounds", 0), acc.get("last", "-")))
        j = api("/read_task/ggg3")
        jump = j.get("jump") or ""
        m = re.search(r"iu=([^&]+)", jump)
        if m:
            ref = jump.replace("CMECloud", "cmecloud")
            d = api("/read_task/apjer?type=7&iu=%s&pageshow&r=%.6f" % (m.group(1), random.random()), ref=ref)
            if d.get("jkey"):
                log("   → 现在可读（拿到 jkey）")
            elif d.get("url"):
                log("   → 冷却中（%s）" % str(d.get("url"))[:70])
            else:
                log("   → 状态: %s" % json.dumps(d, ensure_ascii=False)[:160])


def main():
    arg = (sys.argv[1] if len(sys.argv) > 1 else "").lower()
    tokens = collect_tokens()
    log("鱼儿阅读 青龙脚本（分享版）| %d 个账号" % len(tokens))
    if not tokens:
        log("还没有配置 token —— 看脚本开头：先微信打开邀请链接，再把自己的 token 填到环境变量 YE_TOKEN")
        return
    if arg in ("info", "status", "check"):
        show_info()
        return

    st = load_state()
    st.setdefault("accounts", {})
    today = time.strftime("%Y-%m-%d")

    for idx, tok in enumerate(tokens, 1):
        globals()["TOKEN"] = tok
        u = get_user()
        name = u.get("username") or (tok[-4:])
        log("===== [%d/%d] %s (uid %s) =====" % (idx, len(tokens), name, u.get("id") or "?"))
        if not u:
            log("  token 可能失效（拿不到账号信息），跳过")
            continue

        key = tok[-6:]
        acc = st["accounts"].get(key) or {}
        if acc.get("date") != today:
            acc = {"date": today, "rounds": 0, "last": ""}
        acc["uid"] = u.get("id")
        acc["name"] = name

        ok, tag = do_round()
        if ok:
            acc["rounds"] = int(acc.get("rounds") or 0) + 1
            acc["last"] = time.strftime("%Y-%m-%d %H:%M:%S")
            log("本轮完成 %d 篇" % ok)
        else:
            log("这一轮没读到（可能在冷却 / 今天轮数已满）")
        finish_tips()
        st["accounts"][key] = acc
        save_state(st)

        bal = get_balance()
        if bal is not None:
            log("跑完余额 %.2f 元 | 今日第 %s 轮" % (bal, acc.get("rounds", 0)))
        if WITHDRAW:
            do_withdraw()
    log("结束")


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