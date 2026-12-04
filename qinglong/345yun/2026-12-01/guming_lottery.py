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
古名咖啡（Guming）· 小程序 12 月抽奖 青龙脚本
================================================
协议链路（全部为小程序自身接口，已抓包/解包核实）：
    取码      yyb 云站   POST https://yyb.catttt.com/api/yyb/get-code   {openid, appid}
              yyb-go 面板 POST {YYB_API}/wxapp/getCode                    {ref, app_id}
    登录      POST https://newton.gumingnc.com/newton-buyer/newton/buyer/v3/login/token
              body {channelCode,brandId,latitude,longitude,authorizeCode=<wx.login code>}
              → {accessToken, refreshToken, expiresIn, userId, openId, phone}
    活动配置  GET  https://h5api.gumingnc.com/newton-buyer/newton/buyer/external/front/switch/ab/v2
              → data[key=december-activity-config].value.activityId
    抽奖首页  POST https://h5api.gumingnc.com/newton-buyer/newton/buyer/ump/lottery/december/index
    抽奖      POST https://h5api.gumingnc.com/newton-buyer/newton/buyer/ump/lottery/draw/v2
加密方式（小程序 SDK gm-encrypt：default）：
    AES-128-ECB + PKCS7，输出 base64；请求头 content-type: text/plain,
    gm-encrypt: default, gm-origin-content-type: application/json
    密钥 hex = e88c817cb2ef49b595d876a0cbec0bdf（uat/prod 同一把）
依赖：无（requests 可选；加密优先用 pycryptodome / cryptography，都没有则走内置纯 Python AES）

────────────────────────── 环境变量 ──────────────────────────
账号类（只允许这两个，多账号用换行分隔；openid 优先，WMPF_OPENID 兜底）：
    openid            账号 openid（多账号换行 / & / 逗号 / 空格分隔）
    WMPF_OPENID       同上，兜底
面板（非账号类）：
    YYB_API / YYB_API_BASE   yyb-go 面板地址，默认 http://127.0.0.1:8000
    GM_PROTOCOL        auto(默认) / yyb / yyb-go
推送：
    PUSH_PLUS_TOKEN   PushPlus token（留空则不推送）
可选微调：
    GM_APPID          默认 wx1736dcbd36f4c055（古名咖啡小程序）
    GM_ACTIVITY_ID    直接指定 activityId，跳过 ab 探测
    GM_INDEX_PATH     默认 /newton-buyer/newton/buyer/ump/lottery/december/index
    GM_DRAW_PATH      默认 /newton-buyer/newton/buyer/ump/lottery/draw/v2
    GM_CHANNEL_CODE   默认 20      GM_BRAND_ID  默认 1
    GM_MAX_DRAWS      单账号单次最多抽几发，默认 30（服务端每日 10 次硬限制）
    GM_DRAW_INTERVAL  两发间隔秒（默认 2，随机 ±0.8）
    GM_DEVICE_TOKEN   可选：阿里云 fp 设备 token（不填也能抽，实测通过）
    GM_USE_CACHE      默认 1：token 落盘复用，减少取码/登录
    GM_CACHE_FILE     token 缓存文件路径

────────────────────────── 青龙定时 ──────────────────────────
    5 1,10,16 * * *   （活动 2026-12-01 ~ 12-04，每日 10 次，次数每日 0 点重置）

────────────────────────── 本地调试 ──────────────────────────
    python guming_lottery.py --selftest            # 内置 AES/加解密自检
    python guming_lottery.py --dry-run             # 只查首页，不抽奖
    python guming_lottery.py --token <JWT> --userid <id> --max-draws 1
                                                   # 直接注入会话，跳过取码/登录
"""

import argparse
import base64
import hashlib
import json
import os
import random
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

# Windows 控制台/青龙日志统一 UTF-8，避免中文报 UnicodeEncodeError
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        pass

try:  # requests 只是加速/便利，没有也能跑
    import requests  # type: ignore
except Exception:  # noqa: BLE001
    requests = None  # type: ignore


# ════════════════════════════════════════════════════════════════════════════
# 常量
# ════════════════════════════════════════════════════════════════════════════

VERSION = "1.0.0"

GM_KEY_HEX = "e88c817cb2ef49b595d876a0cbec0bdf"          # uat / prod
GM_KEY_HEX_DEV = "f5f7e3b21cafd7ede6b63b8f40632ca1"      # dev / test（备用）

HOST_NEWTON = "https://newton.gumingnc.com"
HOST_H5API = "https://h5api.gumingnc.com"

API_PREFIX = "/newton-buyer"
P_LOGIN = API_PREFIX + "/newton/buyer/v3/login/token"
P_BEFORE_LOGIN = API_PREFIX + "/newton/buyer/v3/login/beforeLogin"
P_LOGIN_WX = API_PREFIX + "/newton/buyer/v5/login/wx"
P_APPLET_INFO = API_PREFIX + "/newton/buyer/v2/oauth/getAppletInfo"
P_AB = API_PREFIX + "/newton/buyer/external/front/switch/ab/v2"
P_MYINFO = API_PREFIX + "/newton/buyer/member/v3/myInfo"
P_INDEX = API_PREFIX + "/newton/buyer/ump/lottery/december/index"
P_DRAW = API_PREFIX + "/newton/buyer/ump/lottery/draw/v2"

DEFAULT_APPID = "wx1736dcbd36f4c055"
DEFAULT_ACTIVITY_ID = "2126209726273167362"
AB_KEY = "december-activity-config"

MINI_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
           "Chrome/144.0.0.0 Safari/537.36 MicroMessenger/7.0.20.1781(0x6700143B) NetType/WIFI "
           "MiniProgramEnv/Windows WindowsWechat/WMPF WindowsWechat(0x63090a13) "
           "UnifiedPCWindowsWechat(0xf2541a35) XWEB/26134 miniProgram/" + DEFAULT_APPID)

CLOUD_BASE = (os.environ.get("YYB_CLOUD_BASE") or "https://yyb.catttt.com").rstrip("/")

ACTIVITY_STATUS_CN = {1: "未开始", 2: "进行中", 3: "已结束", 4: "已下线"}

# 大奖/免单类奖品识别：抽到就要在日志、汇总、推送里重点标出来
BIG_PRIZE_RE = re.compile(r"免单|0\s*元|零元|全额|霸王餐|免费|赠饮|任意杯")


def is_big_prize(name):
    """免单券 / 0 元券等大头奖品。"""
    return bool(name) and bool(BIG_PRIZE_RE.search(str(name)))


# ════════════════════════════════════════════════════════════════════════════
# AES-128-ECB（优先原生库，兜底纯 Python 实现）
# ════════════════════════════════════════════════════════════════════════════

def _build_sbox():
    """用正反两种乘法生成 AES S-Box（避免手抄 256 项出错）。"""
    p = q = 1
    sbox = [0] * 256
    while True:
        # p *= 3
        p = (p ^ ((p << 1) & 0xFF) ^ (0x1B if p & 0x80 else 0)) & 0xFF
        # q /= 3
        q ^= (q << 1) & 0xFF
        q ^= (q << 2) & 0xFF
        q ^= (q << 4) & 0xFF
        q &= 0xFF
        if q & 0x80:
            q ^= 0x09
        x = q ^ ((q << 1) | (q >> 7)) ^ ((q << 2) | (q >> 6)) ^ \
            ((q << 3) | (q >> 5)) ^ ((q << 4) | (q >> 4))
        sbox[p] = (x ^ 0x63) & 0xFF
        if p == 1:
            break
    sbox[0] = 0x63
    return sbox


_SBOX = _build_sbox()
_INV_SBOX = [0] * 256
for _i, _v in enumerate(_SBOX):
    _INV_SBOX[_v] = _i
_RCON = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1B, 0x36]


def _gmul(a, b):
    r = 0
    for _ in range(8):
        if b & 1:
            r ^= a
        hi = a & 0x80
        a = (a << 1) & 0xFF
        if hi:
            a ^= 0x1B
        b >>= 1
    return r


def _expand_key(key):
    if len(key) != 16:
        raise ValueError("AES-128 key must be 16 bytes")
    w = [list(key[i * 4:i * 4 + 4]) for i in range(4)]
    for i in range(4, 44):
        t = list(w[i - 1])
        if i % 4 == 0:
            t = t[1:] + t[:1]
            t = [_SBOX[b] for b in t]
            t[0] ^= _RCON[i // 4 - 1]
        w.append([w[i - 4][j] ^ t[j] for j in range(4)])
    return [sum(w[4 * r:4 * r + 4], []) for r in range(11)]


def _mix_columns(s):
    out = list(s)
    for c in range(4):
        a0, a1, a2, a3 = s[4 * c:4 * c + 4]
        out[4 * c + 0] = _gmul(a0, 2) ^ _gmul(a1, 3) ^ a2 ^ a3
        out[4 * c + 1] = a0 ^ _gmul(a1, 2) ^ _gmul(a2, 3) ^ a3
        out[4 * c + 2] = a0 ^ a1 ^ _gmul(a2, 2) ^ _gmul(a3, 3)
        out[4 * c + 3] = _gmul(a0, 3) ^ a1 ^ a2 ^ _gmul(a3, 2)
    return out


def _inv_mix_columns(s):
    out = list(s)
    for c in range(4):
        a0, a1, a2, a3 = s[4 * c:4 * c + 4]
        out[4 * c + 0] = _gmul(a0, 14) ^ _gmul(a1, 11) ^ _gmul(a2, 13) ^ _gmul(a3, 9)
        out[4 * c + 1] = _gmul(a0, 9) ^ _gmul(a1, 14) ^ _gmul(a2, 11) ^ _gmul(a3, 13)
        out[4 * c + 2] = _gmul(a0, 13) ^ _gmul(a1, 9) ^ _gmul(a2, 14) ^ _gmul(a3, 11)
        out[4 * c + 3] = _gmul(a0, 11) ^ _gmul(a1, 13) ^ _gmul(a2, 9) ^ _gmul(a3, 14)
    return out


def _encrypt_block(rk, s):
    s = [s[i] ^ rk[0][i] for i in range(16)]
    for rnd in range(1, 11):
        s = [_SBOX[b] for b in s]
        s = [s[(i + 4 * (i % 4)) % 16] for i in range(16)]      # ShiftRows（列主序）
        if rnd != 10:
            s = _mix_columns(s)
        s = [s[i] ^ rk[rnd][i] for i in range(16)]
    return s


def _decrypt_block(rk, s):
    s = [s[i] ^ rk[10][i] for i in range(16)]
    for rnd in range(9, -1, -1):
        s = [s[(i - 4 * (i % 4)) % 16] for i in range(16)]      # InvShiftRows
        s = [_INV_SBOX[b] for b in s]
        s = [s[i] ^ rk[rnd][i] for i in range(16)]
        if rnd != 0:
            s = _inv_mix_columns(s)
    return s


def _py_aes_ecb_encrypt(key, data):
    rk = _expand_key(key)
    pad = 16 - len(data) % 16
    data = data + bytes([pad]) * pad
    out = bytearray()
    for off in range(0, len(data), 16):
        out.extend(_encrypt_block(rk, list(data[off:off + 16])))
    return bytes(out)


def _py_aes_ecb_decrypt(key, data):
    if len(data) % 16:
        raise ValueError("ciphertext length %d not multiple of 16" % len(data))
    rk = _expand_key(key)
    out = bytearray()
    for off in range(0, len(data), 16):
        out.extend(_decrypt_block(rk, list(data[off:off + 16])))
    pad = out[-1]
    if not 1 <= pad <= 16 or bytes(out[-pad:]) != bytes([pad]) * pad:
        raise ValueError("bad PKCS7 padding")
    return bytes(out[:-pad])


def _native_aes():
    """返回 (encrypt, decrypt) 或 None；都用 AES-128-ECB + PKCS7。"""
    try:
        from Crypto.Cipher import AES as _AES  # type: ignore
        from Crypto.Util.Padding import pad as _pad, unpad as _unpad  # type: ignore

        def enc(key, data):
            return _AES.new(key, _AES.MODE_ECB).encrypt(_pad(data, 16))

        def dec(key, data):
            return _unpad(_AES.new(key, _AES.MODE_ECB).decrypt(data), 16)

        return enc, dec
    except Exception:  # noqa: BLE001
        pass
    try:
        from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes  # type: ignore

        def enc(key, data):
            pad = 16 - len(data) % 16
            data = data + bytes([pad]) * pad
            c = Cipher(algorithms.AES(key), modes.ECB()).encryptor()
            return c.update(data) + c.finalize()

        def dec(key, data):
            c = Cipher(algorithms.AES(key), modes.ECB()).decryptor()
            out = c.update(data) + c.finalize()
            pad = out[-1]
            if not 1 <= pad <= 16 or bytes(out[-pad:]) != bytes([pad]) * pad:
                raise ValueError("bad PKCS7 padding")
            return out[:-pad]

        return enc, dec
    except Exception:  # noqa: BLE001
        return None


_NATIVE_AES = _native_aes()

try:
    # 注意：key 是 hex 文本 → 16 字节（AES-128），不是 32 字节
    _GM_KEY = bytes.fromhex(GM_KEY_HEX)
    _GM_KEY_DEV = bytes.fromhex(GM_KEY_HEX_DEV)
except Exception:  # noqa: BLE001
    _GM_KEY = hashlib.md5(GM_KEY_HEX.encode()).digest()      # 理论到不了这里
    _GM_KEY_DEV = hashlib.md5(GM_KEY_HEX_DEV.encode()).digest()


def gm_encrypt(text, key=None):
    """小程序 gm-encrypt：明文 → base64(AES-128-ECB+PKCS7)。"""
    key = key or _GM_KEY
    raw = text.encode("utf-8") if isinstance(text, str) else text
    if _NATIVE_AES:
        out = _NATIVE_AES[0](key, raw)
    else:
        out = _py_aes_ecb_encrypt(key, raw)
    return base64.b64encode(out).decode("ascii")


def gm_decrypt(b64, key=None):
    """小程序 gm-encrypt：base64 → 明文。"""
    key = key or _GM_KEY
    raw = base64.b64decode(b64.strip())
    if _NATIVE_AES:
        out = _NATIVE_AES[1](key, raw)
    else:
        out = _py_aes_ecb_decrypt(key, raw)
    return out.decode("utf-8")


# ════════════════════════════════════════════════════════════════════════════
# HTTP（requests 优先，兜底 urllib；都强制绕过系统代理）
# ════════════════════════════════════════════════════════════════════════════

_DIRECT_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


class HttpResponse(object):
    __slots__ = ("status", "headers", "text")

    def __init__(self, status, headers, text):
        self.status = status
        self.headers = headers or {}
        self.text = text or ""

    def header(self, name, default=""):
        return self.headers.get(name.lower(), default)


def _http(method, url, headers=None, params=None, body=None, timeout=25):
    """统一 HTTP：返回 HttpResponse（不抛 4xx/5xx）。"""
    headers = dict(headers or {})
    if requests is not None:
        sess = requests.Session()
        sess.trust_env = False          # 绕开系统/环境变量代理（本机 7890 常常是死的）
        try:
            r = sess.request(method, url, params=params, data=body, headers=headers,
                             timeout=timeout, allow_redirects=True)
            return HttpResponse(r.status_code,
                                {k.lower(): v for k, v in r.headers.items()},
                                r.text)
        except Exception as exc:  # noqa: BLE001
            raise GmError("网络请求失败 %s %s：%s" % (method, url, exc))
        finally:
            try:
                sess.close()
            except Exception:  # noqa: BLE001
                pass
    # ── urllib 兜底 ──
    if params:
        qs = urllib.parse.urlencode(params, doseq=True)
        url = url + ("&" if "?" in url else "?") + qs
    data = None
    if body is not None:
        data = body.encode("utf-8") if isinstance(body, str) else body
    req = urllib.request.Request(url, data=data, headers=headers, method=method.upper())
    try:
        with _DIRECT_OPENER.open(req, timeout=timeout) as resp:
            return HttpResponse(resp.status,
                                {k.lower(): v for k, v in resp.headers.items()},
                                resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        return HttpResponse(exc.code, {k.lower(): v for k, v in (exc.headers or {}).items()},
                            exc.read().decode("utf-8", "replace"))
    except Exception as exc:  # noqa: BLE001
        raise GmError("网络请求失败 %s %s：%s" % (method, url, exc))


def _http_json(method, url, payload=None, headers=None, params=None, timeout=25):
    hdrs = dict(headers or {})
    body = None
    if method.upper() != "GET" and payload is not None:
        body = json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
        hdrs.setdefault("Content-Type", "application/json")
    resp = _http(method, url, headers=hdrs, params=params, body=body, timeout=timeout)
    return resp


# ════════════════════════════════════════════════════════════════════════════
# 异常 & 日志
# ════════════════════════════════════════════════════════════════════════════

class GmError(Exception):
    """脚本内通用错误。"""


class AuthExpired(GmError):
    """登录态失效（需要重新取码/登录）。"""


class BusinessError(GmError):
    """接口返回业务错误（code != 0）。"""

    def __init__(self, message, code=None, raw=None):
        super().__init__(message)
        self.code = code
        self.raw = raw


def log(msg=""):
    print(msg, flush=True)


def mask(ref):
    s = str(ref or "")
    if len(s) <= 10:
        return s
    return s[:4] + "***" + s[-4:]


# ════════════════════════════════════════════════════════════════════════════
# 账号获取头（照抄 yyb-go skill templates/accounts_head.py，勿另写一套）
#   openid → WMPF_OPENID → YYB_OPENID(面板侧车) → GET {YYB_API}/accounts
# ════════════════════════════════════════════════════════════════════════════

YYB_API_BASE = (os.environ.get("YYB_API") or os.environ.get("YYB_API_BASE")
                or "http://127.0.0.1:8000").rstrip("/")


def _yyb_split_env(raw):
    """环境变量里的账号：换行为主，兼容 & , 空格 混排"""
    return [x.strip() for x in
            str(raw or "").replace("&", "\n").replace(",", "\n").replace(" ", "\n").split("\n")
            if x.strip()]


def _yyb_pick_list(data):
    """data 形态不定：数组 / {items:[]} / {list:[]} / null —— 都得认"""
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for k in ("items", "list", "accounts", "rows", "data"):
            v = data.get(k)
            if isinstance(v, list):
                return v
    return []


def _yyb_is_alive(st):
    """alive / ok / online 视为存活；没给状态就不当过期"""
    if st is None or st == "":
        return True
    return str(st).lower() in ("alive", "ok", "online", "1", "true")


def _yyb_get_json(url, timeout=8):
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with _DIRECT_OPENER.open(req, timeout=timeout) as resp:
        return resp.status, resp.read().decode("utf-8", "replace")


def yyb_fetch_panel_accounts():
    """自动拉取面板账号：GET {YYB_API}/accounts —— 面板侧不勾账号也能用"""
    url = YYB_API_BASE + "/accounts"
    try:
        status, text = _yyb_get_json(url)
    except urllib.error.HTTPError as e:
        raise GmError("面板 %s 返回 HTTP %s：%s" % (url, e.code, e.read()[:120]))
    except Exception as e:  # noqa: BLE001
        raise GmError("连不上面板 %s —— %s\n"
                      "   · yyb-go 面板没启动？地址变了？用 YYB_API 指定，"
                      "例如 YYB_API=http://127.0.0.1:8000" % (url, e))
    try:
        j = json.loads(text)
    except Exception:  # noqa: BLE001
        raise GmError("%s 返回的不是 JSON（HTTP %s），可能打到了别的服务：%s"
                      % (url, status, text[:80]))
    code = j.get("code") if isinstance(j, dict) else None
    if code is None or int(code) != 0:
        msg = j.get("msg") if isinstance(j, dict) else ""
        raise GmError("面板返回业务错误 code=%s msg=%s\n"
                      "   · 账号可能已被删除，刷新面板账号列表后重试" % (code, msg))
    rows = [x for x in _yyb_pick_list(j.get("data")) if isinstance(x, dict)]
    out = []
    for x in rows:
        if not _yyb_is_alive(x.get("status")):
            continue
        ref = x.get("openid") or (str(x["uin"]) if x.get("uin") else "") or (
            str(x["id"]) if x.get("id") is not None else "")
        if not ref:
            continue
        out.append({
            "ref": ref,
            "openid": x.get("openid") or "",
            "uin": str(x["uin"]) if x.get("uin") else "",
            "nickname": x.get("nickname") or "",
            "alias": x.get("alias") or "",
            "from": "panel",
        })
    return out


def yyb_load_accounts():
    """统一入口：返回 [{ref, openid, uin, nickname, alias, from}]，多账号串行处理"""
    for name in ("openid", "WMPF_OPENID"):
        lst = _yyb_split_env(os.environ.get(name))
        if lst:
            return [{"ref": r, "openid": r if r.startswith("o") else "", "uin": "",
                     "nickname": "", "alias": "", "from": "env:" + name} for r in lst]
    panel = _yyb_split_env(os.environ.get("YYB_OPENID"))
    if panel:
        return [{"ref": r, "openid": r, "uin": os.environ.get("YYB_UIN", ""),
                 "nickname": os.environ.get("YYB_NICKNAME", ""), "alias": "",
                 "from": "env:YYB_OPENID"} for r in panel]
    return yyb_fetch_panel_accounts()


def yyb_accounts_or_exit():
    """拿不到账号就非 0 退出（面板/青龙才会显示 failed，而不是空跑 [ok] exit=0）"""
    try:
        lst = yyb_load_accounts()
    except Exception as e:  # noqa: BLE001
        log("❌ 读取账号失败：%s" % e)
        sys.exit(1)
    if not lst:
        log("❌ 没有可用账号。")
        log("   · 青龙/本机：环境变量 openid（优先）或 WMPF_OPENID，多账号换行分隔")
        log("   · yyb-go 面板：确认面板里已有账号；/accounts 只返回存活账号，过期要重新扫码")
        log("   面板地址当前为 %s（可用 YYB_API 覆盖）" % YYB_API_BASE)
        sys.exit(1)
    log("[账号] 来源=%s  共 %d 个%s" % (lst[0]["from"], len(lst),
                                    ("  首个=" + lst[0]["nickname"]) if lst[0]["nickname"] else ""))
    return lst


# ════════════════════════════════════════════════════════════════════════════
# 取码协议 ①：yyb 云站 https://yyb.catttt.com/api/yyb/*
#   信封：{success: true, code: "..."} / {success: false, error: "..."}
# ════════════════════════════════════════════════════════════════════════════

class YybCloud(object):
    name = "yyb"

    def __init__(self, base=None):
        self.base = (base or CLOUD_BASE).rstrip("/")

    def _post(self, path, payload, timeout=30):
        resp = _http_json("POST", self.base + path, payload,
                          headers={"Accept": "application/json", "User-Agent": MINI_UA},
                          timeout=timeout)
        try:
            return json.loads(resp.text or "{}")
        except Exception:  # noqa: BLE001
            raise GmError("云站 %s 返回非 JSON（HTTP %s）：%s"
                          % (path, resp.status, (resp.text or "")[:120]))

    def get_code(self, openid, appid):
        if not openid:
            raise GmError("云站取码需要 openid（当前账号没有 openid，改用 yyb-go 面板）")
        try:
            j = self._post("/api/yyb/get-code", {"openid": openid, "appid": appid})
        except GmError:
            raise
        if not isinstance(j, dict):
            raise GmError("云站取码响应异常：%r" % (j,))
        if j.get("success") and j.get("code"):
            return str(j["code"]), j.get("openid") or openid
        err = j.get("error") or j.get("message") or j.get("msg") or j.get("data") or j
        raise GmError("云站取码失败：%s" % (err if isinstance(err, str) else json.dumps(err, ensure_ascii=False)))

    def available(self):
        return True


# ════════════════════════════════════════════════════════════════════════════
# 取码协议 ②：yyb-go 本机面板 {YYB_API}/wxapp/*
#   信封：{code: 0, msg: "success", data: {...}}，code==0 才算成功
#   取码结果在 data.result，形态不定 → 递归提取，且必须跳过账号类字段
# ════════════════════════════════════════════════════════════════════════════

ACCOUNT_KEYS = frozenset({
    "openid", "open_id", "openId", "unionid", "union_id", "unionId",
    "uin", "uid", "id", "ref", "app_id", "appid", "appId",
    "nickname", "avatar", "avatarUrl", "alias", "status",
})
CODE_KEYS = ("code", "result", "wxCode", "wx_code", "loginCode", "login_code", "jsCode", "js_code")


def _looks_like_wx_code(v):
    """wx.login code 形态：常见 32 位，也有 28/36 位；字母数字，允许 -_。"""
    if not isinstance(v, str):
        return False
    s = v.strip()
    if not (16 <= len(s) <= 128):
        return False
    if s.startswith("{") or s.startswith("["):
        return False
    return all(c.isalnum() or c in "-_" for c in s)


def _walk_for_code(node, depth=0, key=""):
    """递归取 code：账号类键名直接放弃整棵子树（防止把 28 位 openid 当 code）。"""
    if depth > 6:
        return ""
    if key and key in ACCOUNT_KEYS:
        return ""
    if isinstance(node, str):
        s = node.strip()
        if not s:
            return ""
        if (s.startswith("{") and s.endswith("}")) or (s.startswith("[") and s.endswith("]")):
            try:
                return _walk_for_code(json.loads(s), depth + 1, key)
            except Exception:  # noqa: BLE001
                return ""
        if _looks_like_wx_code(s):
            return s
        return ""
    if isinstance(node, dict):
        for k in CODE_KEYS:
            if k in node:
                got = _walk_for_code(node[k], depth + 1, k)
                if got:
                    return got
        for k, v in node.items():
            if k in ACCOUNT_KEYS or k in CODE_KEYS:
                continue
            got = _walk_for_code(v, depth + 1, k)
            if got:
                return got
        return ""
    if isinstance(node, list):
        for item in node:
            got = _walk_for_code(item, depth + 1, key)
            if got:
                return got
    return ""


class YybGoPanel(object):
    name = "yyb-go"

    def __init__(self, base=None):
        self.base = (base or YYB_API_BASE).rstrip("/")

    def _post(self, path, payload, timeout=90):
        resp = _http_json("POST", self.base + path, payload,
                          headers={"Accept": "application/json"}, timeout=timeout)
        try:
            j = json.loads(resp.text or "{}")
        except Exception:  # noqa: BLE001
            raise GmError("面板 %s 返回非 JSON（HTTP %s）：%s"
                          % (path, resp.status, (resp.text or "")[:120]))
        if not isinstance(j, dict):
            raise GmError("面板 %s 响应异常：%r" % (path, j))
        code = j.get("code")
        if code is None or int(code) != 0:
            raise GmError("面板 %s 业务错误 code=%s msg=%s" % (path, code, j.get("msg")))
        return j.get("data")

    def health(self, timeout=3):
        """开工前判死：面板不可达就直接换通道。"""
        try:
            status, text = _yyb_get_json(self.base + "/health", timeout=timeout)
        except Exception:  # noqa: BLE001
            return False
        try:
            j = json.loads(text)
        except Exception:  # noqa: BLE001
            return False
        if isinstance(j, dict) and j.get("code") == 0:
            data = j.get("data")
            if isinstance(data, dict) and data.get("ok") is False:
                return False
            return True
        return False

    def accounts(self):
        status, text = _yyb_get_json(self.base + "/accounts")
        j = json.loads(text)
        if int(j.get("code", -1)) != 0:
            raise GmError("面板 /accounts 业务错误：%s" % j.get("msg"))
        return _yyb_pick_list(j.get("data"))

    def get_code(self, ref, app_id):
        if not ref:
            raise GmError("面板取码缺少 ref（openid/uin/账号ID）")
        data = self._post("/wxapp/getCode", {"ref": ref, "app_id": app_id})
        code = _walk_for_code(data)
        if not code:
            raise GmError("面板取码成功但没解析到 code：%s"
                          % json.dumps(data, ensure_ascii=False)[:200])
        openid = ""
        if isinstance(data, dict):
            openid = data.get("openid") or ""
        return code, openid


def _biz_error(prefix, j):
    """把 {code,msg} 统一成一句人话（msg 为空时不打印 None）。"""
    code = j.get("code") if isinstance(j, dict) else None
    msg = ""
    if isinstance(j, dict):
        msg = j.get("msg") or j.get("message") or j.get("error") or ""
        if isinstance(msg, (dict, list)):
            msg = json.dumps(msg, ensure_ascii=False)
    return ("%s code=%s msg=%s" % (prefix, code, msg)) if msg else ("%s code=%s" % (prefix, code))


# ════════════════════════════════════════════════════════════════════════════
# 古名小程序客户端（gm-encrypt + 抽奖业务）
# ════════════════════════════════════════════════════════════════════════════

class GumingClient(object):
    def __init__(self, channel=20, brand=1, device_token=""):
        self.channel = int(channel)
        self.brand = int(brand)
        self.device_token = (device_token or "").strip()
        self.base_headers = {
            "User-Agent": MINI_UA,
            "Accept": "*/*",
            "Origin": "https://h5.gumingnc.com",
            "Referer": "https://h5.gumingnc.com/",
        }

    # ── 底层 ──────────────────────────────────────────────────────────────
    @staticmethod
    def _parse_body(resp, path):
        text = (resp.text or "").strip()
        if resp.status in (401, 403):
            raise AuthExpired("HTTP %s 登录态失效（%s）" % (resp.status, path))
        if not text:
            raise GmError("空响应（HTTP %s，%s）" % (resp.status, path))
        if text.startswith("{") or text.startswith("["):
            try:
                return json.loads(text)
            except Exception:  # noqa: BLE001
                raise GmError("%s 返回非法 JSON：%s" % (path, text[:120]))
        try:
            plain = gm_decrypt(text)
        except Exception as exc:  # noqa: BLE001
            raise GmError("%s 响应解密失败（%s）：%s" % (path, exc, text[:80]))
        try:
            return json.loads(plain)
        except Exception:  # noqa: BLE001
            raise GmError("%s 解密后不是 JSON：%s" % (path, plain[:120]))

    def _request(self, host, path, payload=None, method="POST", encrypt=True,
                 token=None, userid=None, params=None, timeout=30):
        url = host + path
        headers = dict(self.base_headers)
        if token:
            headers["Authorization"] = "Bearer " + token
        if userid:
            headers["ws_userid"] = str(userid)
        if method.upper() == "GET":
            resp = _http("GET", url, headers=headers, params=params, timeout=timeout)
        elif encrypt:
            body = gm_encrypt(json.dumps(payload or {}, separators=(",", ":"), ensure_ascii=False))
            headers["Content-Type"] = "text/plain"
            headers["gm-encrypt"] = "default"
            headers["gm-origin-content-type"] = "application/json"
            resp = _http("POST", url, headers=headers, body=body, timeout=timeout)
        else:
            body = json.dumps(payload or {}, separators=(",", ":"), ensure_ascii=False)
            headers["Content-Type"] = "application/json"
            resp = _http("POST", url, headers=headers, body=body, timeout=timeout)
        return self._parse_body(resp, path)

    # ── 登录 ──────────────────────────────────────────────────────────────
    def login(self, code):
        """wx.login code → accessToken / userId / openId。"""
        payload = {
            "channelCode": self.channel,
            "brandId": self.brand,
            "latitude": 0,
            "longitude": 0,
            "authorizeCode": code,
        }
        j = self._request(HOST_NEWTON, P_LOGIN, payload, encrypt=True)
        if j.get("code") != 0:
            raise BusinessError(_biz_error("登录失败", j), j.get("code"), j)
        data = j.get("data") or {}
        if not data.get("accessToken"):
            raise BusinessError("登录返回无 accessToken：%s"
                                % json.dumps(j, ensure_ascii=False)[:200], j.get("code"), j)
        return data

    def before_login(self, code):
        """判断是否已注册会员：{isMember: bool}（不需要登录态）。"""
        payload = {"channelCode": self.channel, "brandId": self.brand, "authorizeCode": code}
        j = self._request(HOST_NEWTON, P_BEFORE_LOGIN, payload, encrypt=True)
        if j.get("code") != 0:
            raise BusinessError(_biz_error("beforeLogin 失败", j), j.get("code"), j)
        return j.get("data") or {}

    def applet_info(self, code):
        payload = {"channelCode": self.channel, "brandId": self.brand, "code": code}
        j = self._request(HOST_NEWTON, P_APPLET_INFO, payload, encrypt=True)
        if j.get("code") != 0:
            raise BusinessError(_biz_error("getAppletInfo 失败", j), j.get("code"), j)
        return j.get("data") or {}

    def login_wx(self, code, openid="", phone=None, extra=None):
        """一键注册/登录（手机号授权）：/v5/login/wx。"""
        payload = {
            "channelCode": self.channel,
            "brandId": self.brand,
            "latitude": 0,
            "longitude": 0,
            "code": code,
            "openId": openid or "",
            "memberSource": "",
        }
        if phone:
            payload["phoneEncryptedDataRequest"] = phone
        if extra:
            payload.update(extra)
        j = self._request(HOST_NEWTON, P_LOGIN_WX, payload, encrypt=True)
        if j.get("code") != 0:
            raise BusinessError(_biz_error("注册登录失败", j), j.get("code"), j)
        return j.get("data") or {}

    # ── 会员信息 ──────────────────────────────────────────────────────────
    def member_info(self, token, userid):
        q = gm_encrypt("channelCode=%d&brandId=%d" % (self.channel, self.brand))
        headers = dict(self.base_headers)
        headers.update({
            "Authorization": "Bearer " + token,
            "ws_userid": str(userid),
            "Content-Type": "text/plain",
            "gm-encrypt": "default",
            "gm-origin-content-type": "application/json",
        })
        resp = _http("GET", HOST_NEWTON + P_MYINFO, headers=headers,
                     params={"encryptParam": q}, timeout=30)
        j = self._parse_body(resp, P_MYINFO)
        if j.get("code") != 0:
            raise BusinessError(_biz_error("myInfo", j), j.get("code"), j)
        return j.get("data") or {}

    # ── 活动配置 ──────────────────────────────────────────────────────────
    def fetch_activity_id(self, timeout=20):
        params = json.dumps({
            "abParamList": [{"key": AB_KEY, "shuntType": 0}],
            "channelCode": self.channel,
            "brandId": self.brand,
        }, separators=(",", ":"))
        resp = _http("GET", HOST_H5API + P_AB, headers=dict(self.base_headers),
                     params={"channelCode": self.channel, "brandId": self.brand, "params": params},
                     timeout=timeout)
        try:
            j = json.loads(resp.text or "{}")
        except Exception:  # noqa: BLE001
            raise GmError("ab 配置返回非 JSON：%s" % (resp.text or "")[:120])
        for item in (j.get("data") or []):
            if not isinstance(item, dict):
                continue
            if item.get("key") != AB_KEY:
                continue
            value = item.get("value")
            try:
                cfg = json.loads(value) if isinstance(value, str) else (value or {})
            except Exception:  # noqa: BLE001
                cfg = {}
            aid = str(cfg.get("activityId") or "").strip()
            if aid:
                return aid
        return ""

    # ── 抽奖 ──────────────────────────────────────────────────────────────
    def lottery_index(self, activity_id, token, userid):
        payload = {"channelCode": self.channel, "brandId": self.brand, "activityId": str(activity_id)}
        j = self._request(HOST_H5API, self.index_path, payload, encrypt=False, token=token, userid=userid)
        if j.get("code") != 0:
            raise BusinessError(_biz_error("抽奖首页", j), j.get("code"), j)
        return j.get("data") or {}

    def draw(self, activity_id, consume_type, inventory_id, token, userid):
        payload = {
            "channelCode": self.channel,
            "brandId": self.brand,
            "activityId": str(activity_id),
            "consumeType": int(consume_type),
            "consumptionInventoryId": int(inventory_id),
        }
        if self.device_token:
            payload["deviceToken"] = self.device_token
        j = self._request(HOST_H5API, self.draw_path, payload, encrypt=True, token=token, userid=userid,
                          timeout=40)
        if j.get("code") != 0:
            raise BusinessError(_biz_error("抽奖失败", j), j.get("code"), j)
        return j.get("data") or {}

    # 可被环境变量覆盖（活动换月时只改路径）
    index_path = os.environ.get("GM_INDEX_PATH") or P_INDEX
    draw_path = os.environ.get("GM_DRAW_PATH") or P_DRAW


# ════════════════════════════════════════════════════════════════════════════
# token 缓存（少取码、少登录；失效自动重登）
# ════════════════════════════════════════════════════════════════════════════

def _cache_path():
    p = os.environ.get("GM_CACHE_FILE")
    if p:
        return p
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), ".gm_lottery_tokens.json")


def _cache_enabled():
    return (os.environ.get("GM_USE_CACHE") or "1").strip().lower() not in ("0", "false", "no", "off")


def cache_load():
    if not _cache_enabled():
        return {}
    try:
        with open(_cache_path(), "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:  # noqa: BLE001
        return {}


def cache_save(cache):
    if not _cache_enabled():
        return
    try:
        tmp = _cache_path() + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False, indent=1)
        os.replace(tmp, _cache_path())
    except Exception:  # noqa: BLE001
        pass


def cache_get(cache, ref):
    item = cache.get(ref)
    if not isinstance(item, dict):
        return None
    if not item.get("accessToken"):
        return None
    exp = int(item.get("expiresAt") or 0)
    if exp and time.time() > exp - 300:      # 提前 5 分钟作废
        return None
    return item


def cache_put(cache, ref, acc, login_resp):
    expires_in = int(login_resp.get("expiresIn") or 0)
    cache[ref] = {
        "openid": acc.get("openid") or login_resp.get("openId") or "",
        "userId": login_resp.get("userId") or acc.get("userId") or "",
        "accessToken": login_resp.get("accessToken") or "",
        "refreshToken": login_resp.get("refreshToken") or "",
        "nickname": acc.get("nickname") or "",
        "expiresAt": int(time.time()) + expires_in if expires_in else 0,
        "savedAt": int(time.time()),
    }
    cache_save(cache)


def cache_drop(cache, ref):
    if ref in cache:
        cache.pop(ref, None)
        cache_save(cache)


# ════════════════════════════════════════════════════════════════════════════
# 取码通道选择
# ════════════════════════════════════════════════════════════════════════════

def _protocol_pref():
    p = (os.environ.get("GM_PROTOCOL") or "auto").strip().lower()
    if p in ("yyb", "cloud", "cloud-yyb"):
        return "yyb"
    if p in ("yyb-go", "yybgo", "yyb_go", "panel", "local", "本机"):
        return "yyb-go"
    return "auto"


def get_code(acc, appid):
    """按配置/可用性在两个协议间取码，返回 (code, openid, protocol)。"""
    pref = _protocol_pref()
    cloud = YybCloud()
    panel = YybGoPanel()

    def try_panel():
        return panel.get_code(acc.get("ref") or acc.get("openid"), appid), "yyb-go"

    def try_cloud():
        code, openid = cloud.get_code(acc.get("openid") or acc.get("ref"), appid)
        return (code, openid), "yyb"

    order = []
    if pref == "yyb":
        order = [try_cloud, try_panel]
    elif pref == "yyb-go":
        order = [try_panel, try_cloud]
    else:
        if acc.get("from") == "panel" or panel.health():
            order = [try_panel, try_cloud]
        else:
            order = [try_cloud, try_panel]

    errors = []
    for fn in order:
        try:
            (code, openid), proto = fn()
            if code:
                return code, openid, proto
        except Exception as exc:  # noqa: BLE001
            errors.append("[%s] %s" % ("yyb-go" if fn is try_panel else "yyb", exc))
            continue
    raise GmError("两个通道都没取到 code：\n    " + "\n    ".join(errors))


# ════════════════════════════════════════════════════════════════════════════
# 手机号能力（自动注册用）
# ════════════════════════════════════════════════════════════════════════════

def fetch_phone(acc, appid):
    """取手机号 + encryptedData/iv：云站 /api/yyb/get-phone 或面板 /wxapp/getPhoneNumber。"""
    pref = _protocol_pref()

    def from_cloud():
        resp = _http_json("POST", CLOUD_BASE + "/api/yyb/get-phone",
                          {"openid": acc.get("openid") or acc.get("ref"), "appid": appid, "param2": ""},
                          headers={"Accept": "application/json"}, timeout=40)
        j = json.loads(resp.text or "{}")
        if not j.get("success"):
            raise GmError("云站 get-phone 失败：%s" % (j.get("error") or j.get("message") or j))
        return j

    def from_panel():
        resp = _http_json("POST", YYB_API_BASE + "/wxapp/getPhoneNumber",
                          {"ref": acc.get("ref"), "app_id": appid},
                          headers={"Accept": "application/json"}, timeout=90)
        j = json.loads(resp.text or "{}")
        if int(j.get("code", -1)) != 0:
            raise GmError("面板 getPhoneNumber 失败：%s" % j.get("msg"))
        data = j.get("data") or {}
        out = dict(data) if isinstance(data, dict) else {}
        for k in ("mobile", "phoneNumber", "phone", "encryptedData", "iv", "code"):
            if k in data:
                out[k] = data[k]
        return out

    order = [from_cloud, from_panel] if pref != "yyb-go" else [from_panel, from_cloud]
    errors = []
    for fn in order:
        try:
            j = fn()
            if isinstance(j, dict):
                return j
        except Exception as exc:  # noqa: BLE001
            errors.append(str(exc))
    raise GmError("取手机号失败：%s" % "；".join(errors))


def _pick_phone_payload(phone):
    """从取手机号结果里挑出 {encryptedData, iv}。"""
    if not isinstance(phone, dict):
        return None
    for node in (phone, phone.get("data") if isinstance(phone.get("data"), dict) else None):
        if not isinstance(node, dict):
            continue
        enc = node.get("encryptedData") or node.get("phoneEncryptedData") or ""
        iv = node.get("iv") or ""
        if enc and iv:
            return {"encryptedData": enc, "iv": iv}
    return None


# ════════════════════════════════════════════════════════════════════════════
# 单账号处理
# ════════════════════════════════════════════════════════════════════════════

class AccountResult(object):
    def __init__(self, acc):
        self.acc = acc
        self.ok = False
        self.title = ""
        self.protocol = ""
        self.nickname = ""
        self.mobile = ""
        self.today = 0
        self.daily = 0
        self.prizes = []
        self.big_prizes = []        # 免单/0 元等大奖，单独汇总
        self.note = ""
        self.error = ""

    def summary(self):
        head = self.nickname or mask(self.acc.get("ref"))
        if self.mobile:
            head += " %s" % self.mobile
        lines = ["👤 %s（%s）" % (head, self.protocol or "-")]
        if self.error:
            lines.append("   ❌ %s" % self.error)
        else:
            lines.append("   🎡 今日进度 %s/%s  本次抽中 %d 发" %
                         (self.today, self.daily, len(self.prizes)))
            if self.big_prizes:
                lines.append("   🏆 免单/大奖 %d 张：%s"
                             % (len(self.big_prizes), "、".join(self.big_prizes)))
            for i, name in enumerate(self.prizes, 1):
                mark = "🏆 " if is_big_prize(name) else ""
                lines.append("      %d. %s%s" % (i, mark, name))
            if self.note:
                lines.append("   📝 %s" % self.note)
        return "\n".join(lines)


def _remaining(index_data):
    daily = int(index_data.get("dailyDrawNum") or 0)
    today = int(index_data.get("todayDrawCount") or 0)
    inv = 0
    invs = index_data.get("consumptionInventories") or []
    if invs and isinstance(invs[0], dict):
        inv = int(invs[0].get("consumableInventoryQuantity") or 0)
    left = max(0, daily - today)
    if inv > 0:
        left = min(left, inv)
    if daily <= 0:
        left = inv
    return today, daily, left


def _consume(index_data):
    """从首页数据里取 (consumeType, consumptionInventoryId)。"""
    consume_type, inv_id = 0, 0
    for c in index_data.get("consumptionConfigs") or []:
        if isinstance(c, dict) and c.get("consumeType") is not None:
            consume_type = int(c.get("consumeType"))
            break
    for inv in index_data.get("consumptionInventories") or []:
        if isinstance(inv, dict) and inv.get("consumptionInventoryId") is not None:
            inv_id = int(inv["consumptionInventoryId"])
            break
    return consume_type, inv_id


def run_account(acc, client, args, cache, activity_id, res=None):
    res = res or AccountResult(acc)
    ref = acc.get("ref") or acc.get("openid")
    token, userid = (args.token or "").strip(), (args.userid or "").strip()

    # ① 会话：命令行注入 > 缓存 > 取码登录
    if token and userid:
        res.protocol = "手动会话"
        log("  · 使用命令行注入的 token（跳过取码/登录）")
    else:
        item = cache_get(cache, ref)
        if item:
            token, userid = item.get("accessToken"), item.get("userId")
            res.protocol = "缓存token"
            res.nickname = item.get("nickname") or ""
            log("  · 命中 token 缓存（userId=%s），跳过取码登录" % userid)
        else:
            code, openid, proto = get_code(acc, args.appid)
            res.protocol = proto
            log("  · %s 取码成功 code=%s…" % (proto, code[:8]))
            try:
                data = client.login(code)
            except BusinessError as exc:
                raise GmError("%s（code 多为过期/已用，重跑一次即可）" % exc)
            token = data.get("accessToken") or ""
            userid = str(data.get("userId") or "")
            res.nickname = data.get("nickname") or ""
            if openid:
                acc["openid"] = openid
            cache_put(cache, ref, acc, data)
            log("  · 登录成功 userId=%s token=%s…" % (userid, token[:12]))

    # ② 会员信息（仅展示；失败不影响抽奖）
    try:
        info = client.member_info(token, userid)
        res.nickname = info.get("nickname") or res.nickname
        res.mobile = info.get("mobile") or ""
        status = info.get("memberStatus") or ""
        log("  · 会员：%s  %s  %s" % (res.nickname or "-", res.mobile or "-", status))
    except AuthExpired:
        raise
    except Exception as exc:  # noqa: BLE001
        log("  · 会员信息读取失败（继续抽奖）：%s" % exc)

    # ③ 活动配置
    aid = activity_id
    if not aid:
        try:
            aid = client.fetch_activity_id()
        except Exception as exc:  # noqa: BLE001
            log("  · ab 配置读取失败：%s" % exc)
        aid = aid or DEFAULT_ACTIVITY_ID
    log("  · activityId=%s" % aid)

    # ④ 首页
    try:
        idx = client.lottery_index(aid, token, userid)
    except BusinessError as exc:
        raise GmError("抽奖首页失败：%s" % exc)
    status = idx.get("activityStatus")
    end_time = idx.get("endTime") or ""
    log("  · 活动：%s  %s ~ %s" % (ACTIVITY_STATUS_CN.get(status, status),
                                idx.get("startTime") or "-", end_time or "-"))
    today, daily, left = _remaining(idx)
    res.today, res.daily = today, daily
    if status is not None and int(status) != 2:
        res.ok = True
        res.note = "活动当前不在进行中（%s）" % ACTIVITY_STATUS_CN.get(status, status)
        return res

    if args.dry_run:
        res.ok = True
        res.note = "dry-run：剩余 %d 次未抽" % left
        return res

    consume_type, inv_id = _consume(idx)
    if not inv_id:
        res.ok = True
        res.note = "首页未返回消耗库存（consumptionInventoryId），可能奖品已抽空"
        return res
    log("  · 剩余可抽 %d 次（今日 %d/%d，库存 %s，consumeType=%s）"
        % (left, today, daily, inv_id, consume_type))

    # ⑤ 抽奖循环
    limit = min(int(args.max_draws or 30), left if left > 0 else 0)
    interval = float(os.environ.get("GM_DRAW_INTERVAL") or 2)
    for i in range(limit):
        try:
            data = client.draw(aid, consume_type, inv_id, token, userid)
        except AuthExpired:
            raise
        except BusinessError as exc:
            msg = str(exc)
            log("  ✖ 第 %d 发失败：%s" % (i + 1, msg))
            res.note = "第 %d 发中断：%s" % (i + 1, msg)
            break
        except Exception as exc:  # noqa: BLE001
            log("  ✖ 第 %d 发异常：%s" % (i + 1, exc))
            res.note = "第 %d 发异常：%s" % (i + 1, exc)
            break
        name = data.get("prizeDisplayName") or "未知奖品"
        res.prizes.append(name)
        res.today = min(daily, res.today + 1) if daily else res.today + 1
        if is_big_prize(name):
            res.big_prizes.append(name)
            log("  🏆 第 %d 发：%s   ← 免单/大奖！" % (i + 1, name))
        else:
            log("  🎁 第 %d 发：%s" % (i + 1, name))
        if i + 1 < limit:
            time.sleep(max(0.5, interval + random.uniform(-0.8, 0.8)))

    res.ok = True
    if not limit:
        res.note = "今日次数已用完（%d/%d）" % (today, daily)
    return res


# ════════════════════════════════════════════════════════════════════════════
# 推送
# ════════════════════════════════════════════════════════════════════════════

def push_plus(title, content):
    token = (os.environ.get("PUSH_PLUS_TOKEN") or "").strip()
    if not token:
        log("· 未设置 PUSH_PLUS_TOKEN，跳过推送")
        return
    try:
        resp = _http_json("POST", "https://www.pushplus.plus/send",
                          {"token": token, "title": title, "content": content, "template": "txt"},
                          headers={"Accept": "application/json"}, timeout=25)
        j = json.loads(resp.text or "{}")
        if j.get("code") == 200:
            log("· PushPlus 推送成功")
        else:
            log("· PushPlus 推送失败：%s" % (j.get("msg") or j))
    except Exception as exc:  # noqa: BLE001
        log("· PushPlus 推送异常：%s" % exc)


# ════════════════════════════════════════════════════════════════════════════
# 自检
# ════════════════════════════════════════════════════════════════════════════

def selftest():
    ok = True
    # FIPS-197 附录 C.1（AES-128 单块）
    key = bytes.fromhex("000102030405060708090a0b0c0d0e0f")
    pt = bytes.fromhex("00112233445566778899aabbccddeeff")
    rk = _expand_key(key)
    ct = bytes(_encrypt_block(rk, list(pt)))
    ct_ok = ct.hex() == "69c4e0d86a7b0430d8cdb78070b4c55a"
    pt_back = bytes(_decrypt_block(rk, list(ct)))
    log("AES-128 单块向量：%s（%s）" % ("通过" if ct_ok else "失败", ct.hex()))
    ok = ok and ct_ok and pt_back == pt

    # 自带实现 vs 原生库
    payload = json.dumps({"channelCode": 20, "brandId": 1, "authorizeCode": "0a18RcGa1iiJSM0BRNHa1ONOi838RcGZ"},
                         separators=(",", ":"))
    mine = gm_encrypt(payload)
    if _NATIVE_AES:
        native = base64.b64encode(_NATIVE_AES[0](_GM_KEY, payload.encode())).decode()
        same = mine == native
        log("纯 Python AES 与原生库一致：%s" % ("是" if same else "否"))
        ok = ok and same
    else:
        log("原生 AES 不可用，仅用内置实现")

    # 抓包实样（HAR entry 114 请求体）解密
    sample = ("p1mXCaIk4IAYu/RjzfbRpqt2jcDMIKf5Y1IjE2a9AP+UX+xieNyNyW9tcqo7WngtHXqAtoCF3/w53bFn97xnT4m53i5zrOZEdCq5uzDRKpiv"
              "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")
    expect_start = '{"deviceToken":"V0VCX1BSRUlE'      # 抓包里 deviceToken 就是这段 base64
    try:
        got = gm_decrypt(sample)
        good = got.startswith(expect_start) and '"activityId":"2126209726273167362"' in got
        log("抓包实样解密（draw/v2 请求体）：%s" % ("通过" if good else "失败"))
        if not good:
            log("  得到：%s" % got[:160])
        ok = ok and good
    except Exception as exc:  # noqa: BLE001
        log("抓包实样解密失败：%s" % exc)
        ok = False

    log("自检结果：%s" % ("全部通过" if ok else "存在失败项"))
    return 0 if ok else 1


# ════════════════════════════════════════════════════════════════════════════
# main
# ════════════════════════════════════════════════════════════════════════════

def parse_args(argv=None):
    p = argparse.ArgumentParser(description="古名咖啡 12 月抽奖（yyb / yyb-go 双协议）")
    p.add_argument("--dry-run", action="store_true", help="只查首页不抽奖")
    p.add_argument("--max-draws", type=int, default=int(os.environ.get("GM_MAX_DRAWS") or 30),
                   help="单账号本次最多抽几次（默认 30，受服务端每日 10 次限制）")
    p.add_argument("--appid", default=os.environ.get("GM_APPID") or DEFAULT_APPID, help="小程序 appid")
    p.add_argument("--activity-id", default=os.environ.get("GM_ACTIVITY_ID") or "",
                   help="直接指定 activityId（默认走 ab 探测）")
    p.add_argument("--token", default="", help="调试：注入 accessToken（跳过取码登录）")
    p.add_argument("--userid", default="", help="调试：注入 userId")
    p.add_argument("--selftest", action="store_true", help="内置加密/协议自检")
    p.add_argument("--print-json", action="store_true", help="额外打印原始结果 JSON")
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)

    log("══════════════════════════════════════════════════════")
    log(" 古名咖啡 · 12月抽奖  v%s   %s" % (VERSION, time.strftime("%Y-%m-%d %H:%M:%S")))
    log("══════════════════════════════════════════════════════")

    if args.selftest:
        return selftest()

    try:
        channel = int(os.environ.get("GM_CHANNEL_CODE") or 20)
        brand = int(os.environ.get("GM_BRAND_ID") or 1)
    except Exception:  # noqa: BLE001
        channel, brand = 20, 1
    client = GumingClient(channel=channel, brand=brand,
                          device_token=os.environ.get("GM_DEVICE_TOKEN") or "")

    accounts = yyb_accounts_or_exit()
    cache = cache_load()

    results = []
    for i, acc in enumerate(accounts, 1):
        log("")
        log("── 账号 %d/%d  %s ──" % (i, len(accounts), mask(acc.get("ref"))))
        res = AccountResult(acc)
        try:
            run_account(acc, client, args, cache, args.activity_id, res)
        except AuthExpired as exc:
            # 缓存 token 失效：丢掉重来一次（重新取码登录）
            if (args.token or "").strip():
                res.error = "注入的 token 失效：%s" % exc
            else:
                log("  · 登录态失效，清缓存后重试一次：%s" % exc)
                cache_drop(cache, acc.get("ref"))
                try:
                    run_account(acc, client, args, cache, args.activity_id, res)
                except Exception as exc2:  # noqa: BLE001
                    res.error = str(exc2)
        except Exception as exc:  # noqa: BLE001
            res.error = str(exc)
        if res.error:
            log("  ❌ %s" % res.error)
        results.append(res)
        log(res.summary())

    # 汇总
    log("")
    log("══════════════════════════════════════════════════════")
    total_prizes = sum(len(r.prizes) for r in results)
    total_big = sum(len(r.big_prizes) for r in results)
    ok_accounts = sum(1 for r in results if not r.error)
    log(" 完成：账号 %d/%d 正常，共抽中 %d 发%s"
        % (ok_accounts, len(results), total_prizes,
           ("，其中免单/大奖 %d 张" % total_big) if total_big else ""))
    for r in results:
        if r.prizes:
            log("   · %s：%s" % (r.nickname or mask(r.acc.get("ref")), "、".join(r.prizes)))

    # 免单/大奖单独收口，避免混在长列表里被刷掉
    log("")
    if total_big:
        log(" 🏆 免单/大奖汇总")
        for r in results:
            if r.big_prizes:
                log("   · %s（%s）：%s" % (r.nickname or mask(r.acc.get("ref")),
                                          r.mobile or "无手机号",
                                          "、".join(r.big_prizes)))
    else:
        log(" 🏆 免单/大奖汇总：本次未抽到免单券（继续每日跑，次数每日 0 点重置）")
    log("══════════════════════════════════════════════════════")

    if total_big:
        title = "🏆古名抽奖 %s 免单%d张/共%d发" % (time.strftime("%m-%d"), total_big, total_prizes)
    else:
        title = "古名抽奖 %s 抽中%d发" % (time.strftime("%m-%d"), total_prizes)
    content = "\n\n".join(r.summary() for r in results)
    if total_big:
        content += "\n\n🏆 免单/大奖：%d 张" % total_big
    push_plus(title, content)

    if args.print_json:
        log(json.dumps([{"ref": mask(r.acc.get("ref")), "prizes": r.prizes,
                         "big_prizes": r.big_prizes,
                         "error": r.error, "note": r.note} for r in results],
                       ensure_ascii=False, indent=2))

    if ok_accounts == 0:
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        log("已中断")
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