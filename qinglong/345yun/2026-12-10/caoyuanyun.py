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
草原云自动签到 + 阅读任务（修复版，青龙可直接运行）

修复对照：
- 旧脚本失效点：旧签到/任务活动 ID 过期；旧任务模块返回“没有企业信息”。
- 保留：手机号密码登录、租户初始化、设备令牌、appuserinit、代理与多账号并发。
- 新签到：/tenmacheckin_referral/Api/checkinStatus、/checkin
- 新闻列表：/fcinformation/Information/informationListFront（plate_id=339）
- 阅读足迹（旧路径实测仍可用）：/fcpublic/Memberfootprint/addfootprint
- 阅读完成上报（旧路径实测仍可用）：/fcpublic/yundian/complateReading
- 任务金币回调：/tenma01yyzj_rgzro/Task/taskCoinAdd
- 抽奖：/prize_draw/api/joinLuckyDraw

环境变量：
  CAOYUANYUN_ACCOUNTS       手机号#密码&手机号#密码，可追加 #代理
  CAOYUANYUN_SIGNIN         是否签到，默认 true
  CAOYUANYUN_DO_TASKS       是否阅读任务，默认 true
  CAOYUANYUN_READ_SECONDS   单篇停留秒数，默认 60
  CAOYUANYUN_MAX_TASKS      每轮文章上限，0=全部
  CAOYUANYUN_PARALLEL       并发账号数，默认 3
  CAOYUANYUN_PROXY          固定代理
  CAOYUANYUN_PROXY_API      代理提取 API
  CYY_PLATE_ID              新闻栏目，默认 339
  CYY_CHECKIN_ACTIVITY_ID   签到活动 ID，默认 1
  CYY_PRIZE_ACT_ID          抽奖活动 act_id（可选）
  CYY_TASK_ID               阅读任务 task_id（可选）
  CYY_LEGACY_SIGNIN         true 时回退旧 /api/aossignin/ac_sub
  CYY_TOKEN                iyunxh H5 平台 access_token（token-only 模式）
  CYY_NATIVE_TOKEN         草原云原生 tm_token，用于 cyy.nmgcyy.com.cn 接口
  CYY_MEMBER_ID             原生 member_id
  CYY_H5_USER_ID            iyunxh H5 user_id
  CYY_AFS_TOKENID           滑块 tokenid；留空时每个任务自动取图、解滑块并校验
"""

import base64
import hashlib
import io
import json
import os
import random
import re
import string
import sys
import threading
import time
import uuid
from urllib.parse import quote

import requests

try:
    from Crypto.Cipher import AES
except ImportError:
    AES = None

try:
    from PIL import Image
    import numpy as np
except ImportError:
    Image = None
    np = None

# ============================ 常量 ============================

API = os.getenv("CYY_API", "https://ya.iyunxh.com")
BASE = os.getenv("CYY_BASE", "https://cyy.nmgcyy.com.cn")
STATIC = os.getenv("CYY_STATIC", "https://static2-ya.iyunxh.com")
H5 = os.getenv("CYY_H5", "https://nmgrb.y-h5.iyunxh.com")

APP_ID = "nmgrb"
APP_UA = "TMProject/4.7.0 (iPhone; iOS 17.0; Scale/3.00)"
UA = (
    "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 "
    "(KHTML, like Gecko) TMAppName/caoyuanyun TMAppName/caoyuanyun tm_language/zh-cn"
)

# 旧版鉴权与用户信息
LOGIN_PHONE = BASE + "/member/login/memberLogin"
TENANT_URL = STATIC + "/api/aosbase/_auth_h5init/nmgrb.json"
DT_URL = API + "/api/aosbase/_auth_dt"
APPUSER_URL = API + "/api/aosbase/_auth_appuserinit"
USER_INFO_URL = API + "/api/aosbase/user_info"

# 新签到模块
CHECKIN_STATUS_URL = BASE + "/tenmacheckin_referral/Api/checkinStatus"
CHECKIN_SUBMIT_URL = BASE + "/tenmacheckin_referral/Api/checkin"

# 旧签到（回退用）
LEGACY_SIGN_URL = API + "/api/aossignin/ac_sub"

# 新闻与阅读
NEWS_LIST_URL = BASE + "/fcinformation/Information/informationListFront"
FOOTPRINT_URL = BASE + "/fcpublic/Memberfootprint/addfootprint"
READ_DONE_URL = BASE + "/fcpublic/yundian/complateReading"

# 任务奖励与抽奖
# taskCoinAdd 只服务十马任务中心自己的任务行；task_id 必须来自 /Task/taskInfo，
# 不能用 ya 阅读文章任务 ID 代替。
TASK_REWARD_URL = BASE + "/tenma01yyzj_rgzro/Task/taskCoinAdd"
PRIZE_INFO_URL = BASE + "/prize_draw/api/getActivityInfo"
PRIZE_DRAW_URL = BASE + "/prize_draw/api/joinLuckyDraw"

# 当前 iyunxh H5 活动（2026-12 任务列表实测可读）
LEGACY_ACTIVITY_ID = os.getenv("CYY_LEGACY_ACTIVITY_ID", "11106724")
LEGACY_OPTIONP_ID = os.getenv("CYY_OPTIONP_ID", "34300")
LEGACY_MODULE_ID = os.getenv("CYY_MODULE_ID", "41603")
LEGACY_LOTTERY_ID = os.getenv("CYY_LOTTERY_ID", "baae103051104c234c7408")
LEGACY_TASK_LIST_URL = API + "/api/aosbasemodule/_task_list"
LEGACY_TASK_CREATE_URL = API + "/api/aosbasemodule/task_create"
LEGACY_TASK_DONE_URL = API + "/api/aosbasemodule/task_done"
LEGACY_INTEGRAL_URL = API + "/api/aosbase/self_day_integral"
LEGACY_POINT_URL = API + "/api/aosbasemodule/module-point/self"
LEGACY_LOTTERY_TIMES_URL = API + "/api/aoslottery/ac_lottery_times"
LEGACY_LOTTERY_SUBMIT_URL = API + "/api/aoslottery/ac_sub"

CAPTCHA_GET_URL = API + "/api/basemodule/_captcha_get"
CAPTCHA_CHECK_URL = API + "/api/basemodule/_captcha_check"
CAPTCHA_VERIFY_URL = API + "/api/aosbasemodule/intelverifcode_check"
CAPTCHA_KEY = b"7Pf0cfZPHy1L7PS2PfCfP8r2BGi461LG"
CAPTCHA_IV = b"8RsVKSCH8mQ4l7cu"
CAPTCHA_ALPHA = "twxyz2345678"
CAPTCHA_REFERER = H5 + "/module-study/pass-detail/pass-detail"

ALPHABET36 = "abcdefghijklmnopqrstuvwxyz0123456789"
ALPHABET62 = string.digits + string.ascii_lowercase + string.ascii_uppercase

# ============================ 基础工具 ============================

_TLS = threading.local()
_PRINT_LOCK = threading.Lock()


def log(msg):
    tag = getattr(_TLS, "tag", "")
    line = f"[{time.strftime('%H:%M:%S')}]{tag} {msg}"
    with _PRINT_LOCK:
        print(line, flush=True)


def dbg(msg):
    if os.getenv("CAOYUANYUN_DEBUG", "false").strip().lower() == "true":
        tag = getattr(_TLS, "tag", "")
        with _PRINT_LOCK:
            print(f"[{time.strftime('%H:%M:%S')}]{tag} [debug] {msg}", flush=True)


def md5(s):
    return hashlib.md5(s.encode("utf-8")).hexdigest()


def b64(s):
    return base64.b64encode(s.encode("utf-8")).decode()


def b64d(s):
    return base64.b64decode(s)


def rand_str(n, alphabet=ALPHABET36):
    return "".join(random.choice(alphabet) for _ in range(n))


def guid32():
    return rand_str(32, ALPHABET62)


def aas_key(appkey):
    if not appkey:
        return ""
    even = "".join(appkey[i] for i in range(0, len(appkey), 2))
    odd = "".join(appkey[i] for i in range(1, len(appkey), 2))
    return md5(even + odd)


def signature(tenant):
    appid = str(tenant.get("appid", ""))
    g = guid32()
    ts = str(int(time.time() * 1000))
    return f"{appid};{g};{ts};{md5(appid + g + ts + aas_key(str(tenant.get('appkey', ''))))}"


def pkcs_pad(b):
    pad = 16 - len(b) % 16
    return b + bytes([pad]) * pad


def pkcs_unpad(b):
    if not b:
        return b
    n = b[-1]
    if 0 < n <= 16 and b[-n:] == bytes([n]) * n:
        return b[:-n]
    return b


def aes_encrypt(data, key, iv):
    cipher = AES.new(key, AES.MODE_CBC, iv)
    return cipher.encrypt(pkcs_pad(data))


def aes_decrypt(data, key, iv):
    cipher = AES.new(key, AES.MODE_CBC, iv)
    return pkcs_unpad(cipher.decrypt(data))


def make_keys():
    ts = str(int(time.time() * 1000))
    rnd = rand_str(16)
    key = md5(b64(md5(ts)) + rnd + rnd)
    return ts, rnd, key


def req_key(ts, rnd):
    return md5(b64(ts) + md5(rnd))[:16].encode()


def req_iv(ts, rnd):
    return md5(b64(rnd) + md5(ts))[:16].encode()


def resp_key(ts, rnd):
    return md5(b64(ts) + md5(ts))[:16].encode()


def resp_iv(ts, rnd):
    return md5(rnd)[:16].encode()


def encrypt_body(plain, keys):
    data = base64.b64encode(aes_encrypt(
        plain.encode("utf-8"), req_key(keys[0], keys[1]), req_iv(keys[0], keys[1])
    )).decode()
    return json.dumps({"tm_encrypt_data": data}, ensure_ascii=False)


def decrypt_resp(data, ts, rnd):
    if not data:
        return ""
    raw = aes_decrypt(base64.b64decode(data), resp_key(ts, rnd), resp_iv(ts, rnd))
    return raw.decode("utf-8", "ignore").rstrip("\x00").rstrip()


def truthy(v):
    if v is None:
        return False
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return v != 0
    return str(v).strip().lower() in ("true", "1", "yes")


def code_of(js):
    c = js.get("code", "") if isinstance(js, dict) else ""
    try:
        return int(str(c))
    except Exception:
        return -1


def ok(js):
    return code_of(js) in (0, 200)


def data_of(js):
    d = js.get("data") if isinstance(js, dict) else None
    return d if isinstance(d, dict) else {}


def parse_json(text):
    try:
        return json.loads(text)
    except Exception:
        return {"code": -1, "msg": "响应不是JSON"}


def mask(s):
    if not s:
        return ""
    s = str(s)
    return s if len(s) <= 12 else s[:6] + "..." + s[-6:]


def mask_phone(p):
    return p if not (p and len(p) == 11) else p[:3] + "****" + p[7:]


def cut(s, n):
    s = str(s or "")
    return s if len(s) <= n else s[:n] + "..."


# ============================ 代理 ============================

class ProxyConfig:
    def __init__(self, raw="", host=None, port=0, socks=False, user=None, password=None, error=None):
        self.raw = raw or ""
        self.host = host
        self.port = port
        self.socks = socks
        self.user = user
        self.password = password
        self.error = error

    @staticmethod
    def direct():
        return ProxyConfig()

    def is_direct(self):
        return not self.host

    def has_auth(self):
        return bool(self.user)

    def label(self):
        if self.is_direct():
            return "直连"
        s = ("socks5://" if self.socks else "") + f"{self.host}:{self.port}"
        if self.has_auth():
            s += " (认证)"
        return s

    def url(self):
        if self.is_direct():
            return ""
        auth = f"{self.user}:{self.password}@" if self.has_auth() else ""
        scheme = "socks5://" if self.socks else "http://"
        return scheme + auth + f"{self.host}:{self.port}"

    def to_requests(self):
        if self.is_direct():
            return None
        return {"http": self.url(), "https": self.url()}

    @staticmethod
    def parse(raw):
        s = (raw or "").strip()
        if not s:
            return ProxyConfig.direct()
        scheme = "http"
        idx = s.find("://")
        if idx > 0:
            scheme = s[:idx].lower()
            s = s[idx + 3:]
        socks = scheme.startswith("socks")
        auth = None
        at = s.rfind("@")
        if at >= 0:
            auth = s[:at]
            s = s[at + 1:]
        s = re.sub(r"/.*$", "", s)
        colon = s.rfind(":")
        if colon <= 0:
            return ProxyConfig(raw, error="代理格式应为 host:port")
        host, port_s = s[:colon].strip(), s[colon + 1:].strip()
        try:
            port = int(port_s)
        except ValueError:
            return ProxyConfig(raw, error="代理端口不是数字")
        if not host or not (0 < port <= 65535):
            return ProxyConfig(raw, error="代理 host 或端口无效")
        user = password = None
        if auth:
            if ":" in auth:
                user, password = auth.split(":", 1)
            else:
                user = auth
        return ProxyConfig(raw, host, port, socks, user, password)


def extract_proxy(api_url, timeout=15):
    try:
        r = requests.get(api_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=timeout, proxies=None)
        text = (r.text or "").strip()
    except Exception as e:
        dbg(f"代理提取请求失败: {e}")
        return ""
    if not text:
        return ""
    if text.startswith("{"):
        try:
            js = json.loads(text)
        except Exception:
            return ""
        data = js.get("data")
        arr = data if isinstance(data, list) else (data.get("list") if isinstance(data, dict) else None)
        if arr is None:
            arr = js.get("list")
        if isinstance(arr, list) and arr:
            first = arr[0]
            if isinstance(first, dict):
                return f"{first.get('ip', '')}:{first.get('port', '')}"
            if isinstance(first, str):
                return first.strip()
        msg = str(js.get("message") or js.get("msg") or "")
        return "ERR:" + msg if msg else ""
    return text.split("\n")[0].strip()


def resolve_proxy(account_proxy, api_url, use_proxy=True, tag=""):
    if not use_proxy:
        return ProxyConfig.direct()
    if account_proxy and account_proxy.strip():
        return ProxyConfig.parse(account_proxy)
    if not api_url:
        return ProxyConfig.direct()
    if tag:
        log(f"🌐 为 {tag} 提取代理 IP")
    got = extract_proxy(api_url)
    if got.startswith("ERR:"):
        log(f"❌ 代理提取被拒绝: {got[4:]}")
        return ProxyConfig(raw=got, error=got[4:])
    if not got:
        return ProxyConfig(raw="", error="代理提取失败")
    if not (got.startswith("http") or got.startswith("socks")):
        got = "http://" + got
    p = ProxyConfig.parse(got)
    if p.error:
        log(f"⚠️ 代理不可用({got}): {p.error}")
        return ProxyConfig.direct()
    log(f"🌐 分配代理 {p.label()}")
    return p


# ============================ 账号客户端 ============================

class Cyy:
    def __init__(self, phone="", password="", proxy=None, token="", member_id=0, h5_user_id=0):
        self.phone = phone
        self.password = password
        if isinstance(proxy, str):
            proxy = ProxyConfig.parse(proxy)
        self.proxy = proxy if isinstance(proxy, ProxyConfig) else ProxyConfig.direct()

        self.member_token = token or ""
        self.native_token = os.getenv("CYY_NATIVE_TOKEN", "")
        self.member_id = int(member_id or 0)
        self.h5_user_id = int(h5_user_id or self.member_id or 0)
        self.member_code = ""
        self.tenant = {}
        self.api_dt = ""
        self.access_token = ""
        self.user_id = 0
        self.last_afs_tokenid = ""
        self.token_mode = bool(self.member_token)

        self.s = requests.Session()
        self.s.headers.update({"Accept-Encoding": "gzip", "User-Agent": UA})
        if not self.proxy.is_direct():
            if self.proxy.socks:
                try:
                    import socks  # noqa: F401
                except ImportError:
                    raise RuntimeError("socks5 代理需要先安装 pysocks")
            self.s.proxies = self.proxy.to_requests()

    # ---------- HTTP ----------
    def http_get(self, url, headers=None, timeout=30):
        try:
            r = self.s.get(url, headers=headers or {}, timeout=timeout)
            dbg(f"GET {url} -> {r.status_code}")
            return r.text
        except Exception as e:
            dbg(f"GET {url} 失败 {e}")
            return ""

    def http_post(self, url, headers=None, body="", timeout=30):
        try:
            r = self.s.post(url, data=body.encode("utf-8"), headers=headers or {}, timeout=timeout)
            dbg(f"POST {url} -> {r.status_code} {r.text[:120]}")
            return r.text
        except Exception as e:
            dbg(f"POST {url} 失败 {e}")
            return ""

    def http_bytes(self, url, headers=None, timeout=30):
        try:
            return self.s.get(url, headers=headers or {}, timeout=timeout).content
        except Exception as e:
            dbg(f"下载 {url} 失败 {e}")
            return b""

    # ---------- 登录 ----------
    def login(self):
        if AES is None:
            raise RuntimeError("缺少依赖 pycryptodome：pip install pycryptodome")
        log(f"🔐 手机号登录 {mask_phone(self.phone)}")
        device = uuid.uuid4().hex[:16]
        mac = ":".join("%02X" % random.randint(0, 255) for _ in range(6))
        body = {
            "mobile": self.phone,
            "state": 2,
            "site_code": "00000000000000000000000000000000",
            "code": "",
            "password": self.password,
            "channel_sources": "Default",
            "device_num": device,
            "device_no": device,
            "imei_no": "",
            "mac_no": mac,
        }
        keys = make_keys()
        headers = {
            "Content-Type": "application/json; charset=utf-8",
            "User-Agent": "okhttp/3.12.13",
            "tmencrypt": "1",
            "tmtimestamp": keys[0],
            "tmrandomnum": keys[1],
            "tmencryptkey": keys[2],
        }
        payload = encrypt_body(json.dumps(body, ensure_ascii=False), keys)
        resp = parse_json(self.http_post(LOGIN_PHONE, headers, payload))
        if str(resp.get("code")) != "200":
            raise RuntimeError(f"登录失败: {resp.get('msg') or resp.get('code')}")
        plain = decrypt_resp(resp.get("data", ""), keys[0], keys[1])
        info = parse_json(plain) if plain else {}
        if isinstance(info, str):
            info = parse_json(info)
        token = info.get("token", "")
        if not token:
            raise RuntimeError("登录未返回 token")
        member_info = info.get("member_info") or {}
        self.member_token = token
        self.member_id = int(member_info.get("member_id", 0) or 0)
        self.member_code = str(member_info.get("member_code", "") or "")
        log(f"✅ 登录成功 token={mask(token)} member_id={self.member_id}")

    # ---------- 租户 ----------
    def load_tenant(self):
        resp = parse_json(self.http_get(TENANT_URL, {"User-Agent": UA}))
        if not ok(resp):
            raise RuntimeError(f"租户初始化失败: {resp.get('msg')}")
        data = resp.get("data")
        if isinstance(data, str):
            data = json.loads(b64d(data).decode("utf-8"))
        self.tenant = data or {}
        log(f"🏢 租户 appid={self.tenant.get('appid')} t_id={self.tenant.get('t_id', 2433)}")

    def t_id(self):
        return str(self.tenant.get("t_id", 2433))

    def t_id_in(self):
        return str(self.tenant.get("t_id_in", 2433))

    # ---------- 设备令牌 ----------
    def load_device_token(self):
        dt = str(int(time.time() * 1000)) + str(random.randint(100000000, 999999999))
        resp = parse_json(self.http_get(DT_URL, {
            "Access-T-Id": self.t_id(),
            "Access-T-Id-In": self.t_id_in(),
            "Access-Api-Unique-Token": "1",
            "Access-Api-Dt": dt,
            "User-Agent": UA,
        }))
        if not ok(resp):
            raise RuntimeError(f"获取设备令牌失败: {resp.get('msg')}")
        data = str(resp.get("data", ""))
        if len(data) < 68:
            raise RuntimeError(f"设备令牌异常(长度 {len(data)})")
        self.api_dt = data[32:68]
        log(f"📱 设备令牌 {mask(self.api_dt)}")

    # ---------- 鉴权头 ----------
    def legacy_headers(self, with_user=True):
        h = {
            "Access-T-Id": self.t_id(),
            "Access-T-Id-In": self.t_id_in(),
            "Access-Api-Unique-Token": "1",
            "Access-Wxclient-Type": "wx_app",
            "Access-Api-Signature": signature(self.tenant),
            "Access-Api-Dt": self.api_dt,
            "Content-Type": "application/json",
            "User-Agent": UA,
            "Origin": H5,
            "Referer": H5 + "/",
        }
        if with_user and self.access_token:
            h["Access-Token"] = self.access_token
            h["Access-User-Id"] = str(self.user_id)
        return h

    def activity_headers(self):
        return {
            "token": self.native_token or self.member_token,
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": APP_UA,
            "Referer": BASE + "/",
        }

    def legacy_activity_headers(self):
        return {
            "Access-Token": self.access_token or self.member_token,
            "Access-User-Id": str(self.h5_user_id or self.user_id or self.member_id),
            "Access-T-Id": "2433",
            "Access-T-Id-In": "2433",
            "Access-Api-Unique-Token": "1",
            "Access-Wxclient-Type": "wx_app",
            "Access-Api-Signature": signature(self.tenant),
            "Access-Api-Dt": self.api_dt,
            "Content-Type": "application/json",
            "User-Agent": UA,
            "Origin": H5,
            "Referer": H5 + "/",
        }

    def api_get(self, url):
        return parse_json(self.http_get(url, self.legacy_headers()))

    def api_post(self, url, obj):
        return parse_json(self.http_post(url, self.legacy_headers(), json.dumps(obj, ensure_ascii=False)))

    # ---------- appuserinit ----------
    def app_user_init(self):
        items = {
            "app_user_token": self.member_token,
            "appid": str(self.tenant.get("appid", "")),
            "noncestr": guid32(),
            "phone": "",
            "portrait_url": "/images/default/head.jpg",
            "timestamp": str(int(time.time())),
            "user_id": "0",
            "user_name": "微信用户",
            "wx_openid": "",
            "wx_unionid": "",
        }
        qs = "&".join(f"{k}={quote(str(items[k]), safe='')}" for k in sorted(items.keys()))
        sign = md5(qs + "&appkey=" + str(self.tenant.get("appkey", "")))
        body = dict(items)
        body["signature"] = sign
        resp = parse_json(self.http_post(APPUSER_URL, self.legacy_headers(False), json.dumps(body, ensure_ascii=False)))
        if not ok(resp):
            raise RuntimeError(f"appuserinit 失败: {resp.get('msg')}")
        d = data_of(resp)
        self.access_token = d.get("access_token", "") or ""
        inner = d.get("data") or {}
        self.user_id = int(inner.get("user_id", 0) or 0)
        if not self.access_token:
            raise RuntimeError("未识别 access_token")
        log(f"✅ access_token {mask(self.access_token)} user_id={self.user_id}")

    def prepare(self):
        if not self.token_mode:
            self.login()
        self.load_tenant()
        self.load_device_token()
        self.app_user_init()

    # ---------- 签到 ----------
    def checkin_status(self):
        act_id = os.getenv("CYY_CHECKIN_ACTIVITY_ID", "1")
        url = f"{CHECKIN_STATUS_URL}?activity_id={quote(act_id, safe='')}"
        r = self.s.get(url, headers=self.activity_headers(), timeout=15)
        return parse_json(r.text)

    def checkin_submit(self):
        act_id = os.getenv("CYY_CHECKIN_ACTIVITY_ID", "1")
        request_key = f"{int(time.time() * 1000):x}{random.randint(0, 0xffffffff):08x}"
        body = {"activity_id": act_id, "request_key": request_key}
        r = self.s.post(CHECKIN_SUBMIT_URL, data=body, headers=self.activity_headers(), timeout=15)
        return parse_json(r.text)

    def do_checkin(self):
        status = self.checkin_status()
        if isinstance(status.get("data"), dict) and status["data"].get("signed"):
            log(f"📅 今日已签到：{status['data'].get('signed_at')}")
            return "今日已签到"
        resp = self.checkin_submit()
        if ok(resp):
            log("✅ 签到成功")
            return "签到成功"
        msg = str(resp.get("msg", ""))
        log(f"⚠️ 新签到失败: {msg or resp.get('code')}")
        if truthy(os.getenv("CYY_LEGACY_SIGNIN", "")):
            return self.legacy_signin()
        return "签到失败"

    def legacy_signin(self):
        r = self.api_post(LEGACY_SIGN_URL, {
            "id": os.getenv("LEGACY_SIGN_ACTIVITY_ID", "10609043"),
            "afs_tokenid": "",
            "collect_info": "",
            "longitude": 0,
            "latitude": 0,
        })
        if ok(r):
            gold = data_of(r).get("gold")
            log(f"✅ 旧签到成功 +{gold} 金币")
            return f"签到+{gold}"
        return f"旧签到失败: {r.get('msg') or r.get('code')}"

    # ---------- 金币 ----------
    def cyy_coin(self):
        try:
            r = self.s.get(BASE + "/tenma01yyzj_rgzro/Coin/memberCoin",
                          headers=self.activity_headers(), timeout=15)
            js = parse_json(r.text)
            if ok(js):
                for row in js.get("data") or []:
                    if row.get("type") == "now_coin":
                        return int(row.get("num", 0) or 0)
            return -1
        except Exception as e:
            log(f"⚠️ 金币查询失败: {e}")
            return -1

    def get_gold(self):
        return self.cyy_coin()

    # ---------- iyunxh H5 活动任务 ----------
    def fetch_legacy_tasks(self):
        r = self.s.get(
            LEGACY_TASK_LIST_URL,
            params={
                "offset": 0,
                "count": 30,
                "module_id": LEGACY_MODULE_ID,
                "activity_id": LEGACY_OPTIONP_ID,
            },
            headers=self.legacy_activity_headers(),
            timeout=15,
        )
        js = parse_json(r.text)
        rows = js.get("data") if ok(js) else []
        tasks = []
        for it in rows or []:
            try:
                rule = json.loads(it.get("rule") or "{}")
            except Exception:
                rule = {}
            news_url = rule.get("news_id", "")
            match = re.search(r"ArticleDetail(\d+)", news_url)
            tasks.append({
                "id": it.get("id"),
                "title": it.get("title") or "",
                "article_id": match.group(1) if match else "",
                "news_url": news_url,
                "score": rule.get("score", 1),
                "user_done": truthy(it.get("user_done")),
                "done": truthy(it.get("user_done")),
            })
        return tasks

    def legacy_status(self):
        integral = parse_json(self.s.get(
            LEGACY_INTEGRAL_URL, headers=self.legacy_activity_headers(), timeout=15
        ).text)
        lottery = parse_json(self.s.get(
            LEGACY_LOTTERY_TIMES_URL,
            params={"id": LEGACY_LOTTERY_ID},
            headers=self.legacy_activity_headers(),
            timeout=15,
        ).text)
        return integral, lottery

    def legacy_point(self):
        js = parse_json(self.s.get(
            LEGACY_POINT_URL,
            params={"module_id": LEGACY_MODULE_ID, "activity_id": LEGACY_OPTIONP_ID},
            headers=self.legacy_activity_headers(),
            timeout=15,
        ).text)
        if ok(js):
            return int(data_of(js).get("point", 0) or 0)
        return -1

    def legacy_draw_lottery(self):
        times = parse_json(self.s.get(
            LEGACY_LOTTERY_TIMES_URL,
            params={"id": LEGACY_LOTTERY_ID},
            headers=self.legacy_activity_headers(),
            timeout=15,
        ).text)
        td = data_of(times) if ok(times) else {}
        remain = int(td.get("show_remain", td.get("day_remain", 0)) or 0)
        if remain <= 0:
            log("🎰 今日转盘次数已用完")
            return "无抽奖次数"

        body = {
            "id": LEGACY_LOTTERY_ID,
            "verif_uuid": "",
            "verif_code": "",
            "afs_tokenid": self.last_afs_tokenid or os.getenv("CYY_AFS_TOKENID", ""),
            "collect_info": "",
            "longitude": 0,
            "latitude": 0,
            "device_token": os.getenv("CYY_DEVICE_TOKEN", ""),
        }
        resp = parse_json(self.http_post(
            LEGACY_LOTTERY_SUBMIT_URL, self.legacy_activity_headers(),
            json.dumps(body, ensure_ascii=False)
        ))
        log(f"🎰 转盘响应: {cut(json.dumps(resp, ensure_ascii=False), 160)}")
        if not ok(resp):
            return f"抽奖失败: {resp.get('msg')}"

        prize = data_of(resp)
        if not prize.get("code"):
            return "未中奖"

        ptype = int(prize.get("type") or 0)
        title = prize.get("title") or prize.get("goods_title") or "奖品"
        value = prize.get("value")
        value_text = f" {value}" if value not in (None, "") else ""
        if ptype == 5:
            result = f"金币:{title}{value_text}"
        elif ptype == 4:
            result = f"积分:{title}{value_text}"
        elif ptype == 3:
            result = f"红包:{title}{value_text}"
        else:
            result = f"{title}{value_text}"
        log(f"🎰 转盘结果: {result}")
        return result

    def complete_legacy_task(self, task, read_seconds):
        created = parse_json(self.http_post(
            LEGACY_TASK_CREATE_URL, self.legacy_activity_headers(),
            json.dumps({"task_id": task["id"]}, ensure_ascii=False)
        ))
        record_id = data_of(created).get("task_record_id") if isinstance(created, dict) else None
        if not record_id:
            log(f"  task_create 未返回记录: {cut(json.dumps(created, ensure_ascii=False), 100)}")
            return False
        log(f"  任务记录 {record_id}")

        if task["article_id"]:
            fp = self.footprint(task["article_id"], task["title"], task["news_url"])
            if fp.get("code") == 200:
                log("  足迹记录成功")
            else:
                log(f"  足迹忽略: {cut(fp.get('msg'), 40)}")
            time.sleep(read_seconds + random.uniform(0, 10))
            rd = self.complete_reading(task["article_id"])
            if rd.get("code") == 200:
                log("  阅读完成上报成功")
            else:
                log(f"  上报忽略: {cut(rd.get('msg'), 40)}")

        tokenid = os.getenv("CYY_AFS_TOKENID", "").strip()
        if not tokenid:
            for attempt in (1, 2):
                try:
                    if attempt == 2:
                        log("  🔁 刷新登录态并重试滑块")
                        self.app_user_init()
                    tokenid = Captcha(self).solve()
                    if tokenid:
                        break
                except Exception as e:
                    log(f"  ⚠️ 滑块失败(第 {attempt} 次): {e}")
        if not tokenid:
            log("  ⚠️ 未取得验证 tokenid，跳过任务完成")
            return False
        self.last_afs_tokenid = tokenid

        done_resp = parse_json(self.http_post(
            LEGACY_TASK_DONE_URL, self.legacy_activity_headers(),
            json.dumps({
                "task_record_id": record_id,
                "collect_info": "",
                "afs_tokenid": tokenid,
                "device_token": os.getenv("CYY_DEVICE_TOKEN", ""),
            }, ensure_ascii=False)
        ))
        if ok(done_resp):
            option = data_of(done_resp).get("option") or {}
            reward = option.get("goods_title") or option.get("title") or "-"
            log(f"  ✅ 任务完成，奖励: {reward}")
            return True
        log(f"  task_done 失败: {cut(json.dumps(done_resp, ensure_ascii=False), 100)}")
        return False

    def legacy_read_and_complete(self, read_seconds=60, max_tasks=0):
        tasks = self.fetch_legacy_tasks()
        if not tasks:
            log("未取到 iyunxh 活动任务")
            return "无任务"

        completed = [t for t in tasks if t["user_done"]]
        todo = [t for t in tasks if not t["user_done"]]
        log(f"📋 共 {len(tasks)} 个任务，已完成 {len(completed)}，待完成 {len(todo)}")
        if not todo:
            return "今日任务已全部完成"

        limit = len(todo) if max_tasks <= 0 else min(max_tasks, len(todo))
        done = 0
        for i, task in enumerate(todo[:limit], start=1):
            log(f"📝 任务 {i}/{limit} {task['id']} {cut(task['title'], 24)}")
            try:
                if self.complete_legacy_task(task, read_seconds):
                    done += 1
                    log(f"  🎰 阅读完成后转盘: {self.legacy_draw_lottery()}")
            except Exception as e:
                log(f"  ✗ 任务异常: {e}")
            if i < limit:
                time.sleep(random.uniform(1.0, 3.0))
        return f"完成 {done}/{limit} 个任务"

    # ---------- 阅读任务 ----------
    def fetch_articles(self, page_size=10):
        plate_id = os.getenv("CYY_PLATE_ID", "339")
        params = {"plate_id": plate_id, "index": 1, "page_size": page_size}
        r = self.s.get(NEWS_LIST_URL, params=params, headers=self.activity_headers(), timeout=15)
        payload = parse_json(r.text)
        data = payload.get("data") if isinstance(payload.get("data"), dict) else {}
        items = data.get("list", [])
        articles = []
        for item in items:
            article_id = item.get("information_id") or item.get("article_id") or item.get("id")
            if article_id:
                articles.append({
                    "id": article_id,
                    "title": item.get("information_title") or item.get("title") or "",
                })
        return articles

    def footprint(self, article_id, title, news_id=""):
        keys = make_keys()
        param = json.dumps({"h5url": news_id, "type": 1}, ensure_ascii=False)
        body = {
            "app_id": "fcinformation",
            "native": 1,
            "src": "NewsI004WKDetailViewController",
            "paramStr": param,
            "title": title,
            "pic": "",
            "member_id": self.member_id,
            "intro": " ",
            "article_id": article_id,
            "article_type": "1",
            "wwwFolder": "wwwFolder",
        }
        r = self.s.post(FOOTPRINT_URL, json=body, headers={
            "token": self.native_token or self.member_token,
            "User-Agent": APP_UA,
            "Content-Type": "application/json",
            "tmencrypt": "1",
            "tmencryptkey": keys[2],
            "tmencryptkeynew": keys[2],
            "tmrandomnum": keys[1],
            "tmrandomnumnew": keys[1],
            "tmtimestamp": keys[0],
            "tmtimestampnew": keys[0],
        }, timeout=15)
        return parse_json(r.text)

    def complete_reading(self, article_id):
        body = {"content_id": article_id, "member_id": self.member_id}
        r = self.s.post(READ_DONE_URL, json=body, headers={
            "token": self.native_token or self.member_token,
            "Content-Type": "application/json",
            "guid": str(uuid.uuid4()),
            "User-Agent": APP_UA,
        }, timeout=15)
        return parse_json(r.text)

    def task_reward(self, task_id):
        if not task_id:
            return None
        body = {"task_id": task_id, "count": 1}
        r = self.s.post(TASK_REWARD_URL, data=body, headers=self.activity_headers(), timeout=15)
        return parse_json(r.text)

    def read_articles(self, read_seconds=60, max_tasks=0):
        articles = self.fetch_articles()
        if not articles:
            log("未取到文章列表")
            return "无文章"

        limit = len(articles) if max_tasks <= 0 else min(max_tasks, len(articles))
        done = 0
        for i, article in enumerate(articles[:limit], start=1):
            log(f"📖 第 {i}/{limit} 篇 {article['id']} {cut(article['title'], 24)}")
            fp = self.footprint(article["id"], article["title"])
            if fp.get("code") == 200:
                log("  足迹记录成功")
            else:
                log(f"  足迹忽略: {cut(fp.get('msg'), 40)}")

            time.sleep(read_seconds + random.uniform(0, 10))

            rd = self.complete_reading(article["id"])
            if rd.get("code") == 200:
                log("  阅读完成上报成功")
            else:
                log(f"  上报忽略: {cut(rd.get('msg'), 40)}")

            self.task_reward(os.getenv("CYY_TASK_ID", ""))
            done += 1
            if i < limit:
                time.sleep(random.uniform(1.0, 3.0))
        return f"完成 {done} 篇"

    # ---------- 抽奖 ----------
    def draw_lottery(self):
        act_id = os.getenv("CYY_PRIZE_ACT_ID", "")
        if not act_id:
            log("🎯 未配置 CYY_PRIZE_ACT_ID，跳过抽奖")
            return "跳过抽奖"
        body = {"act_id": act_id}
        r = self.s.post(PRIZE_DRAW_URL, data=body, headers=self.activity_headers(), timeout=15)
        resp = parse_json(r.text)
        log(f"🎰 抽奖响应: {cut(json.dumps(resp, ensure_ascii=False), 120)}")
        return "抽奖完成" if ok(resp) else f"抽奖失败: {resp.get('msg')}"

    # ---------- 主流程 ----------
    def run(self, signin=True, do_tasks=True, read_seconds=60, max_tasks=0):
        ip = self._verify_ip()
        if ip:
            log(f"🌐 出口 IP {ip}（{self.proxy.label()}）")
        else:
            log(f"⚠️ 出口 IP 探测失败（{self.proxy.label()}）")

        self.prepare()
        integral, lottery = self.legacy_status()
        point = self.legacy_point()
        log(f"📊 当日积分响应: {cut(json.dumps(integral, ensure_ascii=False), 120)}")
        log(f"🎰 抽奖次数响应: {cut(json.dumps(lottery, ensure_ascii=False), 120)}")
        if point >= 0:
            log(f"🏅 活动积分 {point}")

        parts = []
        if signin:
            parts.append("签到:" + self.do_checkin())
        if do_tasks:
            parts.append("阅读:" + self.legacy_read_and_complete(read_seconds, max_tasks))
        parts.append("抽奖:" + self.legacy_draw_lottery())

        if point >= 0:
            parts.append(f"活动积分:{point}")
        gold = self.get_gold()
        if gold >= 0:
            log(f"💰 提现金币 {gold}")
            parts.append(f"提现金币:{gold}")
        return "  ".join(parts)

    def _verify_ip(self):
        try:
            r = self.s.get("https://myip.ipip.net", headers={"User-Agent": UA}, timeout=10)
            m = re.search(r"(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})", r.text or "")
            return m.group(1) if m else ""
        except Exception:
            return ""


# ============================ 滑块验证码 ============================

class Captcha:
    def __init__(self, cyy):
        self.cyy = cyy

    @staticmethod
    def _rand(n):
        return "".join(random.choice(CAPTCHA_ALPHA) for _ in range(n))

    @staticmethod
    def _enc(obj, urlencode=False):
        raw = aes_encrypt(json.dumps(obj, ensure_ascii=False).encode("utf-8"), CAPTCHA_KEY, CAPTCHA_IV)
        s = base64.b64encode(raw).decode()
        return quote(s, safe="") if urlencode else s

    def solve(self):
        if Image is None or np is None:
            raise RuntimeError("缺少 pillow/numpy，无法解滑块")
        ts = int(time.time())
        once = self._rand(10)
        sign_obj = {"once": once, "referer": CAPTCHA_REFERER, "timestamp": ts, "type": "1"}
        url = (f"{CAPTCHA_GET_URL}?once={quote(once, safe='')}&referer={quote(CAPTCHA_REFERER, safe='')}"
               f"&timestamp={ts}&type=1&signature={self._enc(sign_obj, True)}")
        log("  [验证码] 取图")
        r = parse_json(self.cyy.http_get(url, self.cyy.legacy_activity_headers()))
        if not ok(r):
            raise RuntimeError(f"获取验证码失败: {r.get('msg')}")
        d = data_of(r)
        token, bg_url, block_url = d.get("token", ""), d.get("background", ""), d.get("block", "")
        if not (token and bg_url and block_url):
            raise RuntimeError("验证码数据不完整")

        log("  [验证码] 下载拼图")
        bg_bytes = self.cyy.http_bytes(bg_url, {"User-Agent": APP_UA})
        blk_bytes = self.cyy.http_bytes(block_url, {"User-Agent": APP_UA})
        bg = Image.open(io.BytesIO(bg_bytes)).convert("RGB")
        blk = Image.open(io.BytesIO(blk_bytes)).convert("RGBA")
        w, h = blk.size
        W, H = bg.size
        if w > W:
            raise RuntimeError("拼图尺寸异常")
        log(f"  [验证码] 背景 {W}x{H}，拼图 {w}x{h}")

        bg_arr = np.asarray(bg, dtype=np.float64)
        blk_arr = np.asarray(blk, dtype=np.float64)
        cands = self.locate(bg_arr, blk_arr)
        log("  [验证码] 缺口候选 " + ", ".join(f"{n}={x}" for n, x in cands))
        for name, x in cands:
            if x + 60 > W - 1:
                continue
            track = self._build_track(x)
            payload = {"x": x, "width": W, "track": track}
            body = {"token": token, "data": self._enc(payload), "referer": CAPTCHA_REFERER, "type": "1"}
            r2 = parse_json(self.cyy.http_post(
                CAPTCHA_CHECK_URL, self.cyy.legacy_activity_headers(),
                json.dumps(body, ensure_ascii=False)
            ))
            d2 = r2.get("data") or {}
            if not ok(r2) or not d2 or not truthy(d2.get("result")):
                log(f"    [x] {cut(r2.get('msg'), 50)}")
                continue
            validate = d2.get("token", "")
            body3 = {"validate": validate, "verif_type": 3, "afs_uuid": "", "source": "yundian"}
            r3 = parse_json(self.cyy.http_post(
                CAPTCHA_VERIFY_URL, self.cyy.legacy_activity_headers(),
                json.dumps(body3, ensure_ascii=False)
            ))
            d3 = r3.get("data") or {}
            tokenid = d3.get("tokenid", "") if isinstance(d3, dict) else ""
            if ok(r3) and tokenid:
                log(f"    [OK] afs_tokenid {mask(tokenid)}")
                return tokenid
            log(f"    [warn] 智能验证: {cut(r3.get('msg'), 50)}")
        raise RuntimeError("全部候选位置验证失败")

    @staticmethod
    def locate(bg_arr, blk_arr):
        W = bg_arr.shape[1]
        H = bg_arr.shape[0]
        w = blk_arr.shape[1]
        alpha = blk_arr[:, :, 3] / 255.0
        mask = alpha > 0.02
        if not mask.any():
            raise RuntimeError("拼图没有有效像素")
        rows = np.where(mask.any(axis=1))[0]
        y0, y1 = int(rows.min()), int(rows.max())
        y1 = min(y1, H - 1)

        t_pix = blk_arr[:, :, :3] * alpha[:, :, None]
        t_norm = float((alpha * (blk_arr[:, :, :3] ** 2).sum(axis=2)).sum())
        region = bg_arr[y0:y1 + 1]
        a = alpha[y0:y1 + 1]
        tp = t_pix[y0:y1 + 1]
        scores = []
        for x in range(0, W - w + 1):
            sub = region[:, x:x + w, :]
            d8 = float((a * (sub ** 2).sum(axis=2)).sum())
            d9 = float((a * (sub * tp).sum(axis=2)).sum())
            scores.append(d9 / np.sqrt(d8 * t_norm) if d8 > 0 and t_norm > 0 else 0.0)
        scores = np.array(scores)
        ncc_max_x = int(np.argmax(scores))

        col_mean = bg_arr.sum(axis=2).mean(axis=0)
        win = min(w, 20)
        best_x, best_v = 0, float("inf")
        for x in range(0, max(1, W - win + 1)):
            v = float(col_mean[x:x + win].mean())
            if v < best_v:
                best_v, best_x = v, x
        ncc_min_x = int(np.argmin(scores)) if len(scores) else 0

        bright = bg_arr.sum(axis=2) / 3.0
        dark_x, dark_best = 0, -1e9
        for x in range(0, W - w + 1):
            win_b = bright[y0:y1 + 1, x:x + w]
            inside = float((a * win_b).sum()) / max(1e-6, float(a.sum()))
            outside = float(win_b.mean())
            diff = outside - inside
            if diff > dark_best:
                dark_best, dark_x = diff, x
        return [("ncc_max", ncc_max_x), ("bright_min", best_x), ("dark_max", dark_x), ("ncc_min", ncc_min_x)]

    @staticmethod
    def _build_track(target):
        v = random.uniform(1.4, 1.8)
        total = float(target)
        fast_end = 0.72 * total
        x = 0.0
        track = []
        while x < total - 0.5 and len(track) < 99:
            if x < fast_end:
                x += v + random.uniform(-0.2, 0.2)
            else:
                x += max(0.2, (total - x) * v / (total - fast_end + 1.0)) + random.uniform(-0.15, 0.15)
            track.append({"x": round(x, 1), "y": 0, "time": 100})
        if not track:
            track.append({"x": target, "y": 0, "time": 100})
        else:
            track[-1]["x"] = target
        return track


# ============================ 入口 ============================

def parse_accounts(raw):
    out = []
    for item in re.split(r"[&\n]", raw):
        item = item.strip()
        if not item:
            continue
        if "#" not in item:
            log(f"账号格式错误（应为 手机号#密码）: {cut(item, 20)}")
            continue
        parts = item.split("#", 2)
        phone, pwd, own_proxy = parts[0].strip(), parts[1].strip(), (parts[2].strip() if len(parts) > 2 else "")
        if phone and pwd:
            out.append((phone, pwd, own_proxy))
        else:
            log(f"账号密码为空: {cut(phone, 12)}")
    return out


def notify(title, content):
    with _PRINT_LOCK:
        print(f"\n📢 {title}\n{content}\n")


def run_account(idx, total, phone, pwd, own_proxy, cfg):
    _TLS.tag = f" [{mask_phone(phone)}]"
    log(f"▶ 账号 {idx}/{total} 开始")
    pcfg = ProxyConfig.direct()
    try:
        if cfg["use_proxy"]:
            if own_proxy or cfg["proxy_api"]:
                pcfg = resolve_proxy(own_proxy, cfg["proxy_api"], True, mask_phone(phone))
                if pcfg.error:
                    raise RuntimeError(pcfg.error)
            elif cfg["proxy"]:
                pcfg = ProxyConfig.parse(cfg["proxy"])
                if pcfg.error:
                    raise RuntimeError(pcfg.error)
                log(f"🌐 固定代理 {pcfg.label()}")
        c = Cyy(phone, pwd, pcfg)
        summary = c.run(
            signin=cfg["signin"],
            do_tasks=cfg["do_tasks"],
            read_seconds=cfg["read_seconds"],
            max_tasks=cfg["max_tasks"],
        )
        log("✅ 账号完成")
        return True, f"✅ {mask_phone(phone)} {summary}"
    except Exception as e:
        log(f"❌ 账号失败: {e}")
        return False, f"❌ {mask_phone(phone)} {e}"
    finally:
        _TLS.tag = ""


def run_all(accounts, cfg):
    parallel = max(1, min(cfg["parallel"], len(accounts)))
    results = [None] * len(accounts)

    def worker(i):
        results[i] = run_account(i + 1, len(accounts), accounts[i][0], accounts[i][1], accounts[i][2], cfg)

    if parallel <= 1:
        for i in range(len(accounts)):
            worker(i)
            if i < len(accounts) - 1:
                time.sleep(2)
        return results

    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=parallel, thread_name_prefix="cyy") as pool:
        futures = [pool.submit(worker, i) for i in range(len(accounts))]
        concurrent.futures.wait(futures)
    return results


def main():
    with _PRINT_LOCK:
        print("=" * 56)
        print("🌾 草原云 自动签到/阅读任务（修复版）")
        print("=" * 56)

    token = os.getenv("CYY_TOKEN", "").strip()
    raw = os.getenv("CAOYUANYUN_ACCOUNTS", "").strip()

    if token and not raw:
        cfg = {
            "proxy": os.getenv("CAOYUANYUN_PROXY", "").strip(),
            "proxy_api": os.getenv("CAOYUANYUN_PROXY_API", "").strip(),
            "signin": os.getenv("CAOYUANYUN_SIGNIN", "true").strip().lower() == "true",
            "do_tasks": os.getenv("CAOYUANYUN_DO_TASKS", "true").strip().lower() == "true",
            "read_seconds": int(os.getenv("CAOYUANYUN_READ_SECONDS", "60")),
            "max_tasks": int(os.getenv("CAOYUANYUN_MAX_TASKS", "0")),
            "parallel": 1,
            "use_proxy": False,
        }
        c = Cyy(
            token=token,
            member_id=os.getenv("CYY_MEMBER_ID", "0"),
            h5_user_id=os.getenv("CYY_H5_USER_ID", os.getenv("CYY_MEMBER_ID", "0")),
        )
        summary = c.run(
            signin=cfg["signin"],
            do_tasks=cfg["do_tasks"],
            read_seconds=cfg["read_seconds"],
            max_tasks=cfg["max_tasks"],
        )
        notify("草原云 token 任务完成", summary)
        return

    if not raw:
        with _PRINT_LOCK:
            print("❌ 未配置账号，请设置环境变量 CAOYUANYUN_ACCOUNTS 或 CYY_TOKEN")
            print("   账号格式: 手机号#密码&手机号#密码")
        return

    accounts = parse_accounts(raw)
    if not accounts:
        with _PRINT_LOCK:
            print("❌ 没有有效账号")
        return

    def env_int(name, default):
        try:
            return int(os.getenv(name, str(default)).strip())
        except ValueError:
            return default

    cfg = {
        "proxy": os.getenv("CAOYUANYUN_PROXY", "").strip(),
        "proxy_api": os.getenv("CAOYUANYUN_PROXY_API", "").strip(),
        "signin": os.getenv("CAOYUANYUN_SIGNIN", "true").strip().lower() == "true",
        "do_tasks": os.getenv("CAOYUANYUN_DO_TASKS", "true").strip().lower() == "true",
        "read_seconds": env_int("CAOYUANYUN_READ_SECONDS", 60),
        "max_tasks": env_int("CAOYUANYUN_MAX_TASKS", 0),
        "parallel": env_int("CAOYUANYUN_PARALLEL", 3),
    }
    cfg["use_proxy"] = bool(cfg["proxy"] or cfg["proxy_api"])

    with _PRINT_LOCK:
        print(f"📧 共 {len(accounts)} 个账号 | 并发 {cfg['parallel']} | 签到={cfg['signin']} "
              f"任务={cfg['do_tasks']} 阅读={cfg['read_seconds']}s 上限={cfg['max_tasks'] or '全部'}")
        print("=" * 56)

    results = [r for r in run_all(accounts, cfg) if r]
    success = sum(1 for r in results if r[0])
    with _PRINT_LOCK:
        print(f"\n{'=' * 56}\n📊 完成 {success}/{len(accounts)} 个账号\n{'=' * 56}")
    notify("草原云任务完成", f"成功 {success}/{len(accounts)}\n" + "\n".join(r[1] for r in results))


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