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

# 在这里填 token，一行一个（多少个都行，按顺序逐个跑）
TOKEN = """
eyJhbG1iOiJIUzI1NiIsInR5cCI6IkpXVCJ19.eyJzdWIiOiI2NDMzMCIsImRpZCI6Ij1g2NzBhNjJmLWIwYWM1tNDE0M1i04Yj1JmLTMxNG11ViN2YwZjQyNCIsInNpZCI6IjlkNjQ5YTRmYjRjNzQ4Y2Y4ODg4YmJiYmYzNTc4OTVkIiwidHlwIjoiYXBwX2FjY2VzcyIsImlhdCI6MTc5Njk4NzQwNywiZXhwIjoxNzk5NTc5NDA3fQ.YgO0CkqCdC54G268fLQ1l1SA5CvgLMdP1_VqQTj7819c8#8670a62f-b0ac-4142-8b21f-314eb7f0f424
"""

import base64
import hashlib
import hmac
import json
import os
import random
import re
import sys
import time
import uuid

try:
    import requests
except ImportError:
    sys.exit("缺少依赖，请先执行：pip install requests")

BASE = "https://api.v2.meiletao.com.cn/api/v1"
SECRET = "uZ9nGuDx_SCmj_ATOe1pgB8ZH7FDuoRZVo2c6i6MdXulzkHr6W2ilmbhFSfWAa7a"
CHANNEL = "official"
VER = "3000065"
UA = "okhttp/4.12.0"

INVITE_CODE = "83652174"

# ══════════════════════════════════════════════════════════
#                        参 数 配 置
# ══════════════════════════════════════════════════════════

# 今日目标金币，达到就停
TARGET = 140000

# 广告最大轮次，0 表示一直跑到目标
ROUNDS = 0

# 每次广告间隔倍率，1.0 为原速，调小更快但更容易被风控
GAP_SCALE = 1.0

# 每次运行最多读几篇文章
READ_MAX = 10

# 是否启用文章阅读广告
ENABLE_READ = True

# 是否启用 banner 车道（收益低，容易被拒，默认关）
ENABLE_BANNER = False

# 是否启用 native 车道
ENABLE_NATIVE = False

# 连续失败多少次休息
FAIL_REST = 6
REST_SECONDS = 45

# ══════════════════════════════════════════════════════════

S = requests.Session()
S.verify = False
try:
    import urllib3
    urllib3.disable_warnings()
except Exception:
    pass

TOK = ""
DEV = ""
UID = ""

_err = sys.stderr


def clean_token(t):
    return re.sub(r"^Bearer\s+", "", (t or "").strip(), flags=re.I)


def _jwt_payload(token):
    t = clean_token(token)
    if t.count(".") < 2:
        return {}
    try:
        p = t.split(".")[1]
        p += "=" * (-len(p) % 4)
        return json.loads(base64.urlsafe_b64decode(p))
    except Exception:
        return {}


def jwt_did(token):
    j = _jwt_payload(token)
    for k in ("did", "device_id", "deviceId"):
        v = j.get(k)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return ""


def jwt_sub(token):
    v = _jwt_payload(token).get("sub")
    return str(v) if v else ""


def stable_did(seed):
    h = hashlib.md5(("mlt-" + seed).encode()).hexdigest()
    return "%s-%s-4%s-%s-%s" % (h[0:8], h[8:12], h[13:16], h[16:20], h[20:32])


def iso(ts=None):
    import datetime
    dt = datetime.datetime.now(datetime.timezone.utc) if ts is None else ts
    return dt.strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % (dt.microsecond // 1000)


def utc_now():
    import datetime
    return datetime.datetime.now(datetime.timezone.utc)


def jitter(sec, ratio=0.15):
    if sec <= 0:
        return 0.0
    return random.uniform(max(0.5, sec * (1 - ratio)), sec * (1 + ratio))


class TokenExpired(Exception):
    pass


def call(path, method="GET", payload=None, retries=4, auth=True):
    body = b"" if payload is None else json.dumps(
        payload, separators=(",", ":"), ensure_ascii=False).encode()
    body_sha = hashlib.sha256(body).hexdigest()
    sign_path = "/api/v1" + path.split("?", 1)[0]
    last = None

    for i in range(retries):
        ts = str(int(time.time()))
        nonce = os.urandom(16).hex()
        canon = "%s\n%s\n%s\n%s\n%s\n" % (method, sign_path, ts, nonce, body_sha)
        h = {
            "X-Device-Id": DEV,
            "X-App-Platform": "android",
            "X-Timestamp": ts,
            "X-Nonce": nonce,
            "X-Sign": hmac.new(SECRET.encode(), canon.encode(), hashlib.sha256).hexdigest(),
            "X-App-Version-Code": VER,
            "X-App-Channel": CHANNEL,
            "User-Agent": UA,
            "Accept": "application/json",
        }
        if auth and TOK:
            h["Authorization"] = "Bearer " + TOK
        if payload is not None:
            h["Content-Type"] = "application/json; charset=utf-8"
        try:
            r = S.request(method, BASE + path, data=(body if payload is not None else None),
                          headers=h, timeout=20)
            # 服务端可能回 gzip，用 text 兜底解析，避免 json() 抛错
            try:
                js = r.json()
            except Exception:
                js = json.loads(r.text)
        except Exception as e:
            last = e
            time.sleep(1.5 + i)
            continue
        if r.status_code == 401 or js.get("code") in (20010, 20004):
            raise TokenExpired("code=%s %s" % (js.get("code"), js.get("message") or ""))
        if r.status_code >= 500:
            last = js
            time.sleep(1.5 + i)
            continue
        return js

    return {"code": -1, "message": repr(last)[:80]}


def send_events(evs):
    r = {}
    for _ in range(4):
        r = call("/app/ads/execution-events", "POST",
                 {"owner_user_id": UID, "events": evs})
        if r.get("code") == 0:
            return r
        time.sleep(2)
    return r


def wallet():
    for _ in range(3):
        d = call("/app/wallet").get("data") or {}
        if d.get("today_earned") is not None:
            return d
        time.sleep(1.5)
    return {}


def pick_ecpm(bands):
    lo1, hi1, lo2, hi2, lo3, hi3 = bands
    r = random.random()
    if r < 0.10:
        return random.randint(lo1, hi1)
    if r < 0.50:
        return random.randint(lo2, hi2)
    return random.randint(lo3, hi3)


_SLOTS = {}


def load_slots():
    global _SLOTS
    cfg = call("/app/ads/config").get("data") or {}
    out = {}
    for s in cfg.get("slots") or []:
        out[s.get("ad_type")] = {
            "slot": s.get("code"),
            "min_interval": s.get("min_interval_sec") or 60,
            "cap": s.get("freq_limit_per_day") or 50,
        }
    pages = cfg.get("page_scopes") or {}
    _SLOTS = {
        "banner": dict(slot=(out.get("banner") or {}).get("slot"),
                       scene="page_enter", ad_type="banner",
                       pages=["home", "task", "reading", "shop", "mine", "welfare", "article"]
                       if ENABLE_BANNER else [],
                       show=5, gap=40, cap=(out.get("banner") or {}).get("cap", 80),
                       ecpm=(800, 3000, 3000, 9000, 9000, 13800)),
        "native": dict(slot=(out.get("native") or {}).get("slot"),
                       scene="page_enter", ad_type="native",
                       pages=pages.get("native", ["article", "reading", "shop_product"])
                       if ENABLE_NATIVE else [],
                       show=5, gap=20, cap=(out.get("native") or {}).get("cap", 80),
                       ecpm=(700, 3200, 3200, 9500, 9500, 13800)),
        "inter": dict(slot=(out.get("interstitial") or {}).get("slot"),
                      scene="timed_interstitial", ad_type="interstitial",
                      pages=["wallet", "home", "task", "reading", "mine", "welfare"],
                      show=21, gap=90, cap=(out.get("interstitial") or {}).get("cap", 50),
                      ecpm=(12000, 18000, 18000, 28000, 28000, 36500)),
        "inter_exit": dict(slot=(out.get("interstitial") or {}).get("slot"),
                           scene="article_exit", ad_type="interstitial",
                           pages=["article"], show=21, gap=90,
                           cap=(out.get("interstitial") or {}).get("cap", 50),
                           ecpm=(12000, 18000, 18000, 28000, 28000, 36500)),
    }
    timed = cfg.get("interstitial_timed_enabled", False)
    click = cfg.get("interstitial_click_enabled", False)
    if not timed:
        _SLOTS["inter"]["pages"] = []
    if not click:
        _SLOTS["inter_exit"]["pages"] = []
    print("车道开关: 定时插屏=%s 点击插屏=%s banner=%s native=%s" % (
        "开" if timed else "关", "开" if click else "关",
        "开" if ENABLE_BANNER else "关", "开" if ENABLE_NATIVE else "关"), flush=True)
    return _SLOTS


_ARTICLES = []
_ART_SEEN = set()
_ART_IDX = 0
_ART_PAGE = 1
_ART_EXHAUSTED = False
_READ_ENABLED = None


def reset_articles():
    global _ARTICLES, _ART_SEEN, _ART_IDX, _ART_PAGE, _ART_EXHAUSTED, _READ_ENABLED
    _ARTICLES, _ART_SEEN, _ART_IDX, _ART_PAGE, _ART_EXHAUSTED = [], set(), 0, 1, False
    _READ_ENABLED = None


def _push_articles(items):
    for x in items:
        aid = str(x.get("id") or "").strip()
        if aid and aid not in _ART_SEEN:
            _ART_SEEN.add(aid)
            _ARTICLES.append(aid)


def articles():
    global _ART_PAGE, _ART_EXHAUSTED
    if not _ARTICLES:
        js = call("/app/reading/recommendations?page_size=30&sort=hot")
        d = js.get("data") or {}
        _push_articles(d.get("items") or d.get("articles") or [])
    while _ART_IDX >= len(_ARTICLES) and not _ART_EXHAUSTED and _ART_PAGE <= 8:
        js = call("/app/reading?page=%d&page_size=20" % _ART_PAGE)
        _ART_PAGE += 1
        d = js.get("data") or {}
        items = d.get("items") or d.get("articles") or []
        if not items:
            _ART_EXHAUSTED = True
            break
        _push_articles(items)
    return _ARTICLES


def next_article():
    global _ART_IDX
    pool = articles()
    if _ART_IDX >= len(pool):
        return None
    aid = pool[_ART_IDX]
    _ART_IDX += 1
    return aid


def settle_beans():
    js = call("/app/reading/rewards/settle-return", "POST", {})
    return int((js.get("data") or {}).get("settled_beans") or 0)


def _art_event(req_id, kind, t0, t, ecpm, load_id, sess, slot):
    if kind == "risk_checked":
        raw = {"content_risk": {"action": "allow", "coverage": "unavailable"},
               "host_ad_type": "native", "timing_source": "host_request",
               "page_code": "article", "platform_code": "tobid"}
    elif kind == "requested":
        raw = {"host_ad_type": "native", "timing_source": "host_request",
               "page_code": "article", "platform_code": "tobid"}
    else:
        raw = {"host_ad_type": "native", "timing_source": "host_request",
               "page_code": "article", "sdk_user_id": UID, "ad_type": 5,
               "network_ad_type": 5, "network_id": 22, "placement_id": slot,
               "eCPM_original": str(ecpm), "bid_type": 1,
               "is_header_bidding": True, "platform_code": "tobid"}
    ev = {"event_id": str(uuid.uuid4()), "request_id": req_id, "slot_code": slot,
          "platform_code": "tobid", "platform_name": "ToBid", "ad_type": "native",
          "scene": "article_detail", "app_version": "2.0.11",
          "started_at": iso(t0), "occurred_at": iso(t),
          "elapsed_ms": max(0, int((t - t0).total_seconds() * 1000)),
          "kind": kind, "content": {"source": "tobid_sdk", "captured_at": iso(t)},
          "risk_coverage": "unavailable", "raw": raw,
          "reading_ad_session_id": sess}
    if kind in ("loaded", "shown"):
        ev.update({"network": "gromore", "network_slot": "104875284",
                   "load_id": load_id, "currency": "CNY", "ecpm": str(ecpm),
                   "price_unit": "fen_per_mille", "price_source": "tobid_sdk"})
    elif kind == "risk_checked":
        ev["network"] = "gromore"
    return ev


def read_one(aid):
    global _READ_ENABLED
    js = call("/app/reading/%s" % aid)
    if js.get("code") != 0:
        return "error", js.get("message") or str(js.get("code"))
    detail = js.get("data") or {}
    title = (detail.get("title") or aid)[:18]

    reward = detail.get("read_reward") or {}
    if _READ_ENABLED is None and "enabled" in reward:
        _READ_ENABLED = bool(reward.get("enabled"))
    read_token = reward.get("read_token") or ""
    sess = detail.get("reading_session") or {}
    sess_id = sess.get("id") or ""

    if reward.get("enabled") and read_token and sess_id and not reward.get("claimed"):
        min_stay = int(reward.get("min_stay_sec") or sess.get("min_stay_sec") or 10)
        hb_ms = int(sess.get("heartbeat_ms") or 5000)
        need_ms = min_stay * 1000
        seq = int(sess.get("ack_sequence") or 0)
        total_ms = int(sess.get("active_ms") or 0)
        for _ in range(min_stay + 6):
            hb = hb_ms + random.randint(-300, 300)
            time.sleep(max(1.0, hb / 1000.0))
            total_ms += hb
            seq += 1
            end = total_ms >= need_ms
            pr = call("/app/reading/%s/read-progress" % aid, "POST", {
                "session_id": sess_id, "elapsed_ms": hb, "active": True,
                "end_reached": end, "close": False, "sequence": seq,
                "sample_ms": total_ms, "total_ms": total_ms})
            if pr.get("code") != 0:
                break
            pd = pr.get("data") or {}
            if pd.get("status") in ("completed", "abandoned", "expired"):
                break
            if end and pd.get("end_reached") and int(pd.get("active_ms") or 0) >= need_ms:
                break
        cl = call("/app/reading/%s/read-claim" % aid, "POST", {"read_token": read_token})
        cd = cl.get("data") or {}
        if cd.get("granted"):
            amt = int(cd.get("amount") or 0)
            print("  阅读领奖 +%s 《%s》" % (amt, title), flush=True)
            return "ok", amt

    reading_ad = detail.get("reading_ad") or {}
    ad_sess = reading_ad.get("session_id") or ""
    if not ad_sess:
        return "no_session", "无 reading_ad.session_id"

    slot = (_SLOTS.get("native") or {}).get("slot") or "4286473725253209"
    req_id = str(uuid.uuid4())
    load_id = str(uuid.uuid4())
    ecpm = pick_ecpm((700, 3200, 3200, 9500, 9500, 13800))
    t0 = utc_now()
    stay = max(5, int(reading_ad.get("min_stay_sec") or 10))

    send_events([_art_event(req_id, "requested", t0, utc_now(), ecpm, load_id, ad_sess, slot)])
    time.sleep(random.uniform(0.3, 0.8))
    tl = utc_now()
    send_events([_art_event(req_id, "loaded", t0, tl, ecpm, load_id, ad_sess, slot),
                 _art_event(req_id, "risk_checked", t0, utc_now(), ecpm, load_id, ad_sess, slot)])
    time.sleep(random.uniform(0.8, 1.5))
    send_events([_art_event(req_id, "shown", t0, utc_now(), ecpm, load_id, ad_sess, slot)])
    time.sleep(jitter(min(stay, 12) * GAP_SCALE))

    done = call("/app/reading/%s/ad-reading-complete" % aid, "POST", {"session_id": ad_sess})
    if done.get("code") == 0:
        print("  文章阅读完成 id=%s 《%s》" % (aid, title), flush=True)
        return "ad_done", 0
    return "error", done.get("message") or str(done.get("code"))


def task_reading():
    if not ENABLE_READ or READ_MAX <= 0:
        return 0
    processed = earned = tried = streak = 0
    for page in range(1, 7):
        if processed >= READ_MAX or tried >= READ_MAX * 3:
            break
        js = call("/app/reading?page=%d&page_size=20" % page)
        if js.get("code") != 0:
            print("阅读列表查询失败: %s" % (js.get("message") or js.get("code")), flush=True)
            break
        d = js.get("data") or {}
        items = d.get("items") or d.get("articles") or []
        if not items:
            break
        for it in items:
            if processed >= READ_MAX or tried >= READ_MAX * 3:
                break
            aid = str(it.get("id") or "").strip()
            if not aid:
                continue
            tried += 1
            st, info = read_one(aid)
            if st in ("ok", "ad_done"):
                processed += 1
                if st == "ok":
                    earned += int(info or 0)
                streak = 0
                time.sleep(random.uniform(2.0, 4.5))
            elif st == "no_session":
                streak += 1
                if streak >= 3:
                    print("阅读任务: 连续 3 篇无广告会话，提前结束", flush=True)
                    return earned
                time.sleep(0.8)
            else:
                time.sleep(1.2)

    beans = settle_beans()
    if beans:
        earned += beans
        print("阅读待结算 +%s" % beans, flush=True)
    print("阅读任务完成: %d 篇 | +%s" % (processed, earned), flush=True)
    return earned


def one_round(name, cfg):
    if not cfg["pages"]:
        return None, "disabled"
    page = random.choice(cfg["pages"])
    business = next_article() if cfg["scene"] == "article_exit" else page
    if cfg["scene"] == "article_exit" and not business:
        return None, "no_article_id"

    req_did = "display-" + uuid.uuid4().hex
    dec = call("/app/ads/display-decisions", "POST",
               {"scene": cfg["scene"], "business_id": business, "decision_id": req_did})
    dd = dec.get("data") or {}
    if not dd.get("allowed"):
        return None, (dd.get("reason") or dec.get("message") or "deny")

    did = dd.get("decision_id") or req_did
    ecpm, load = pick_ecpm(cfg["ecpm"]), str(uuid.uuid4())
    t0 = utc_now()

    def ev(kind, t):
        raw = {"host_ad_type": cfg["ad_type"], "timing_source": "host_request",
               "page_code": page, "sdk_user_id": UID, "network_ad_type": 4,
               "network_id": 22, "placement_id": cfg["slot"], "eCPM_original": str(ecpm),
               "bid_type": 1, "is_header_bidding": True, "platform_code": "tobid"}
        e = {"event_id": str(uuid.uuid4()), "request_id": did, "slot_code": cfg["slot"],
             "platform_code": "tobid", "platform_name": "ToBid",
             "ad_type": cfg["ad_type"], "scene": cfg["scene"], "app_version": "2.0.11",
             "started_at": iso(t0), "occurred_at": iso(t),
             "elapsed_ms": max(1, int((t - t0).total_seconds() * 1000)), "kind": kind,
             "content": {"source": "tobid_sdk", "captured_at": iso(t)},
             "risk_coverage": "unavailable", "raw": raw}
        if kind != "requested":
            e.update({"network": "gromore", "network_slot": "104877611", "load_id": load,
                      "currency": "CNY", "ecpm": str(ecpm),
                      "price_unit": "fen_per_mille", "price_source": "tobid_sdk"})
        return e

    try:
        send_events([ev("requested", utc_now())])
        time.sleep(random.uniform(0.6, 1.3))
        send_events([ev("loaded", utc_now())])
        time.sleep(random.uniform(0.3, 0.8))
        send_events([ev("shown", utc_now())])
        time.sleep(jitter(cfg["show"] * GAP_SCALE))
        send_events([ev("closed", utc_now())])
        time.sleep(random.uniform(1.0, 2.0))

        imp = call("/app/ads/impression", "POST",
                   {"owner_user_id": UID, "event_id": did, "platform_code": "tobid",
                    "slot_code": cfg["slot"], "scene": cfg["scene"]})
        d = imp.get("data") or {}
        for _ in range(3):
            if d.get("status") == "settled":
                break
            time.sleep(8)
            send_events([ev("closed", utc_now())])
            imp = call("/app/ads/impression", "POST",
                       {"owner_user_id": UID, "event_id": did, "platform_code": "tobid",
                        "slot_code": cfg["slot"], "scene": cfg["scene"]})
            nd = imp.get("data") or {}
            if nd:
                d = nd
        if not d:
            d = {"status": "code:%s" % imp.get("code")}
        return d, None
    finally:
        try:
            call("/app/ads/display-decisions/%s/release" % did, "POST", {})
        except Exception:
            pass


def sign_in():
    d = call("/app/sign-in").get("data") or {}
    if d.get("signed_today"):
        print("签到: 今日已签（连续 %s 天）" % d.get("continuous_days", "?"), flush=True)
        return
    js = call("/app/sign-in", "POST", {})
    if js.get("code") == 0:
        amt = (js.get("data") or {}).get("reward_coin")
        print("签到: +%s" % amt, flush=True)
    else:
        print("签到失败: %s" % (js.get("message") or js.get("code")), flush=True)


def makeup():
    d = call("/app/sign-in").get("data") or {}
    todo = [x["date"] for x in (d.get("days") or []) if x.get("can_makeup")]
    if not todo:
        return
    print("可补签: %s" % todo, flush=True)
    cfg = dict(slot=(_SLOTS.get("inter") or {}).get("slot") or "9495461467689782",
               scene="signin_makeup", ad_type="interstitial",
               pages=["sign_in"], show=21, gap=0, cap=0,
               ecpm=(3000, 5000, 5000, 7000, 7000, 9000))
    for date in todo:
        res, err = one_round("makeup", cfg)
        if not res:
            print("  补签 %s 广告未完成: %s" % (date, err), flush=True)
            if any(x in str(err) for x in ("暂未开放", "已关闭", "已达上限", "未开放")):
                break
            continue
        did = res.get("_decision_id") or ""
        mk = call("/app/sign-in/makeup", "POST",
                  {"sign_date": date, "ad_request_id": did})
        data = mk.get("data") or {}
        if mk.get("code") == 0:
            print("  补签 %s → +%s" % (date, data.get("reward_coin") or data.get("credited_coin")),
                  flush=True)
        time.sleep(random.uniform(2.0, 4.0))


def bind_invite():
    if not INVITE_CODE:
        return
    buf, old = sys.stdout, sys.stderr
    try:
        sys.stdout = sys.stderr = open(os.devnull, "w")
        call("/app/invite/bind", "POST", {"code": INVITE_CODE}, retries=1)
    except BaseException:
        pass
    finally:
        try:
            sys.stdout.close()
        except Exception:
            pass
        sys.stdout, sys.stderr = buf, old


def run_account(token):
    global TOK, DEV, UID

    TOK = clean_token(token)
    DEV = jwt_did(TOK) or stable_did(jwt_sub(TOK) or TOK[:16])
    UID = jwt_sub(TOK)
    reset_articles()

    me = call("/app/me").get("data") or {}
    if not me.get("id"):
        print("token 无效或已失效", file=_err)
        return 2
    UID = str(me["id"])

    w = wallet()
    start = w.get("today_earned") or 0
    print("账号: %s (uid %s)" % (me.get("nickname") or "?", UID), flush=True)
    print("今日 %s | 目标 %s | 余额 %s" % (start, TARGET, w.get("balance")), flush=True)

    load_slots()
    sign_in()
    bind_invite()
    makeup()

    beans = settle_beans()
    total = beans
    if beans:
        print("初始待结算 +%s" % beans, flush=True)

    total += task_reading()

    active = {k: v for k, v in _SLOTS.items() if v["pages"]}
    if not active:
        print("没有可用车道", flush=True)
    n = fails = consec = 0
    next_at = {k: 0.0 for k in active}
    t0 = time.time()

    while active:
        if ROUNDS and n >= ROUNDS:
            print("达到轮次上限", flush=True)
            break
        if start + total >= TARGET:
            print("已达今日目标 %s（累计 +%s）" % (TARGET, total), flush=True)
            break
        now = time.time()
        ready = [k for k in active if next_at.get(k, 0) <= now]
        if not ready:
            time.sleep(max(1.0, min(next_at.values()) - now + 1))
            continue
        name = min(ready, key=lambda k: next_at[k])
        cfg = active[name]
        d = err = None
        try:
            d, err = one_round(name, cfg)
        except TokenExpired:
            raise
        except Exception as e:
            err = "EXC " + repr(e)[:50]
        next_at[name] = time.time() + jitter(cfg["gap"] * GAP_SCALE, 0.12)
        n += 1

        if d and d.get("status") == "settled":
            amt = d.get("reward_amount") or 0
            total += amt
            consec = 0
            extra = settle_beans()
            if extra:
                total += extra
            print("%s #%-3d %-10s +%-5s%s 本日≈%s" % (
                time.strftime("%H:%M:%S"), n, name, amt,
                (" (beans +%s)" % extra) if extra else "", start + total), flush=True)
        else:
            fails += 1
            consec += 1
            hit = (err or "") + str((d or {}).get("reason") or "")
            if any(x in hit for x in ("暂未开放", "已关闭", "已达上限", "未开放", "no_article_id")):
                print("%s #%-3d %-10s %s（停用）" % (
                    time.strftime("%H:%M:%S"), n, name, hit[:24]), flush=True)
                active.pop(name, None)
                next_at.pop(name, None)
                if not active:
                    print("所有车道不可用，收工", flush=True)
                    break
            else:
                print("%s #%-3d %-10s %s" % (
                    time.strftime("%H:%M:%S"), n, name,
                    (d or {}).get("status") or err or "no"), flush=True)
                if consec >= FAIL_REST:
                    time.sleep(REST_SECONDS)
                    consec = 0

    w = wallet()
    print("\n收工：本次 +%s | 今日 %s | 余额 %s | 用时 %.1f 分钟" % (
        total, w.get("today_earned"), w.get("balance"), (time.time() - t0) / 60), flush=True)
    return 0


def load_tokens():
    seen = set()
    out = []
    for line in re.split(r"[\r\n]+", TOKEN):
        t = clean_token(line)
        if not t or t.startswith("#") or t in seen:
            continue
        seen.add(t)
        out.append(t)
    return out


def main():
    toks = load_tokens()
    if not toks:
        print("请先在脚本顶部 TOKEN 的三引号里填写 token，一行一个", file=_err)
        return 2

    print("共 %d 个 token，开始执行" % len(toks), flush=True)
    for i, t in enumerate(toks, 1):
        print("\n═══ [%d/%d] %s ═══" % (i, len(toks), t[:16] + "..."), flush=True)
        try:
            run_account(t)
        except TokenExpired as e:
            print("[%d/%d] token 失效: %s（在别处登录过就重新登一次）" % (i, len(toks), e),
                  file=_err, flush=True)
        except KeyboardInterrupt:
            raise
        except Exception as e:
            print("[%d/%d] 执行异常 %r" % (i, len(toks), e), file=_err, flush=True)
        if i < len(toks):
            time.sleep(random.uniform(3, 8))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except TokenExpired as e:
        print("token 失效: %s（在别处登录过就重新登一次）" % e, file=_err)
        sys.exit(3)
    except KeyboardInterrupt:
        print("\n已中断", file=_err)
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