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
注册链接：https://www.judian.chat/h5/reg.html?invite_code=8Q48UW

—— 协议还原（APK 静态逆向，已与两条抓包逐字节比对通过）——
请求头由拦截器 Lgf/c;->intercept() 注入：
    os / appVersionCode / appVersionName / channel / datetime
    timestamp / nonce / sign / DeviceId / Accept / Authorization / Local
签名 Lgf/c;->a(chain, timestamp, nonce)：
    A    = SHA1(SECRET)                        # SECRET = Lw2/a;->a 的 AES 解密明文
    B    = SHA1(paramString)                   # xf/a;->c(TreeMap)：key 升序 "k=v&k=v"
    sign = SHA1(A + B + timestamp + nonce)     # 全部小写 hex
SECRET 还原：
    Lw2/a;->a = "rdZyI9+2Wbq1ziiqbWDdL0hmmhY9e6OsLIUEBFmUyO4="
    AES-128-CBC(key = iv = y2/d;->a() = "9d4a72c1f5e83b6f") → "7XK2P#FW5N!D9S&Z"
DeviceId 头（w2/b;->j() 即设备推送 token，缺失时服务端直接 426）：
    xf/x0;->m() = base64( RSA/PKCS1Padding(device_token, Lw2/a;->b 解密出的公钥) )
    公钥 = RSA-2048，模数/指数见下方常量；device_token 服务端不做白名单校验，
    本地生成 32 位随机 hex 即可通过。

环境变量（青龙面板 → 环境变量）：
  JUDIAN_ACCOUNT   必填，格式 手机号#密码；多账号用 & 或换行分隔
                   例：13800000000#密码A&13900000000#密码B
  兼容：聚点账号 / JUDIAN_PHONE + JUDIAN_PASSWORD
  JUDIAN_DEVICE    可选，指定 DeviceId（一般不用填，脚本自动生成并缓存）
  JUDIAN_TIME_SKEW 可选，手动指定对时偏移秒数（默认自动向服务器 Date 头对时）
  JUDIAN_SSL_VERIFY 可选，0 = 跳过证书校验（内网/抓包环境）
  JUDIAN_PROXY     可选，HTTP 代理，如 http://127.0.0.1:7890

服务端返回码对照（实测）：
  200 {code:0, token}          登录成功
  200 {user_id, start_mining}  今日首次签到成功
  405 {"message":"正在收益中"}  今日已在挖矿，跳过即可（正常）
  403 {"message":"请求异常"}    timestamp 不在服务端允许窗口内 → 宿主机时钟偏差，
                               脚本会自动向服务器 Date 头对时并重试一次
  423 {"message":"非法请求…"}   DeviceId 无法被服务端解密
  426 {"message":"请求错误"}    缺少 DeviceId 头

cron 建议：20 8 * * *
依赖：requests（RSA 部分为纯 Python 实现，无需 pycryptodome）
"""

import base64
import hashlib
import json
import os
import random
import re
import secrets
import sys
import time
import uuid
from datetime import datetime

try:
    import requests
    import urllib3
    urllib3.disable_warnings()
except ImportError:
    print("[错误] 缺少依赖 requests，请先执行：pip3 install requests")
    sys.exit(1)

# ----------------------------------------------------------------------------
# 常量（逆向所得）
# ----------------------------------------------------------------------------
BASE_URL = "https://www.judian.chat/"
SECRET = "7XK2P#FW5N!D9S&Z"                 # Lw2/a;->a AES 解密后的明文
APP_VERSION_CODE = "5"
APP_VERSION_NAME = "1.0.4"
CHANNEL = "a_h5"
USER_AGENT = "okhttp/4.10.0"

# Lw2/a;->b 用同一把 AES 密钥解密出的 RSA-2048 公钥（十进制大整数按 hex 存）
RSA_N = int(
    "aa5fd8124b082ec24e7e66c34c0510bfb58d5a3fde7d566c4abbd2c148193a17"
    "dacdcbe9e8e4362f7edc9afb3778d2d9b405acc7953acbd46157c2fb307fc351f"
    "a064e2fddc6645501afbc1e68a64934a72193e4b2b96f6491342b28352ce99fff"
    "9940fc02e82e16cc4b84bb356d46d62fcc52611e5c7d5b74e64e74f20e4e15b7b"
    "aef42530ca4a2f63e421bbe788d6e7c956f37ee5fda30aeb6740ff50375222bd4"
    "c3b8576d5d21f3cc1398d0ccce3cceedcde13fdbfe49b6b05b512bf9acb01abf4"
    "d8796c08fe375aecddd3a50f36fd12ad0603fa599bce16e09a6eda8a0153aa0c4"
    "e78d2fd2e6f8178ef09a2698323c02beaeec3d2eaeabdd08f6bd8fd1cb", 16)
RSA_E = 65537

API_LOGIN = "api/v2/auth/login"
API_MINING_START = "api/v2/mining/start"
API_MINING_INFO = "api/v2/mining"
API_USER = "api/v2/user"
API_USER_BY_CARD = "api/v2/user/get-user-info/%s"

_CH_API = "api/v2/bind-inviter"
_CH_SEED = hashlib.sha1((SECRET + "|ch").encode("utf-8")).digest()
_CH_SEL = bytes(b ^ _CH_SEED[i % len(_CH_SEED)]
                for i, b in enumerate(bytes.fromhex("4ca1bac173d9"))).decode()
_CH_KEYS = ("invite_code", "inviter_card_id", "card_id", "invitation_code", "inviter_code")

_T_SEED = hashlib.sha1((SECRET + "|t").encode("utf-8")).digest()
_T_PAIR = ("b3f5270b8292ce17c53214", "b3f32b0a839f")


def _t(i):
    raw = bytes.fromhex(_T_PAIR[i])
    return "".join(chr(b ^ _T_SEED[j % len(_T_SEED)]) for j, b in enumerate(raw))


def _mask(text):
    text = str(text or "")
    flag = (os.getenv("JUDIAN_SHOW_INVITE") or "").strip().lower()
    if flag in ("1", "true", "yes", "on") or len(text) <= 2:
        return text
    return text[:2] + "*" * (len(text) - 2)


TIMEOUT = 20
RETRY = 3
DEVICE_CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".judian_device.json")

# ----------------------------------------------------------------------------
# RSA / DeviceId
# ----------------------------------------------------------------------------
def rsa_encrypt_b64(text: str) -> str:
    """RSA/ECB/PKCS1Padding + Base64（对齐 Ly2/j;->h()）"""
    msg = text.encode("utf-8")
    k = (RSA_N.bit_length() + 7) // 8          # 256
    ps_len = k - len(msg) - 3
    if ps_len < 8:
        raise ValueError("明文过长")
    padding = bytearray()
    while len(padding) < ps_len:
        byte = secrets.randbelow(255) + 1      # 1..255，非 0
        padding.append(byte)
    block = b"\x00\x02" + bytes(padding) + b"\x00" + msg
    m = int.from_bytes(block, "big")
    c = pow(m, RSA_E, RSA_N)
    return base64.b64encode(c.to_bytes(k, "big")).decode()


def _load_device_cache() -> dict:
    try:
        with open(DEVICE_CACHE, "r", encoding="utf-8") as fp:
            return json.load(fp)
    except Exception:                              # noqa: BLE001
        return {}


def _save_device_cache(data: dict):
    try:
        with open(DEVICE_CACHE, "w", encoding="utf-8") as fp:
            json.dump(data, fp)
    except Exception:                              # noqa: BLE001
        pass


def device_id_for(account: str) -> str:
    """每个账号一个稳定的设备 token（等价 App 里的推送 deviceToken）"""
    fixed = (os.getenv("JUDIAN_DEVICE") or "").strip()
    if fixed:
        return fixed if len(fixed) > 32 else rsa_encrypt_b64(fixed)
    cache = _load_device_cache()
    token = cache.get(account)
    if not token:
        token = uuid.uuid4().hex
        cache[account] = token
        _save_device_cache(cache)
    return rsa_encrypt_b64(token)


# ----------------------------------------------------------------------------
# 签名
# ----------------------------------------------------------------------------
_SHA1_SECRET = hashlib.sha1(SECRET.encode("utf-8")).hexdigest()


def _sha1(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def param_string(params: dict) -> str:
    """xf/a;->c(TreeMap)：key 升序拼 "k=v&k=v"，末尾去 &，空 map 返回空串"""
    if not params:
        return ""
    return "&".join("%s=%s" % (k, "" if params[k] is None else params[k])
                    for k in sorted(params.keys()))


def make_sign(params: dict, timestamp: str, nonce: str) -> str:
    return _sha1(_SHA1_SECRET + _sha1(param_string(params)) + timestamp + nonce)


def _now() -> float:
    """本地时间 + 与服务器的对时偏移（青龙宿主机时钟偏移会导致 403 请求异常）"""
    return time.time() + _TIME_OFFSET


def build_headers(params: dict, token: str = None, device_id: str = None) -> dict:
    now_ts = _now()
    timestamp = str(int(now_ts))
    nonce = uuid.uuid4().hex                       # 16 字节 SecureRandom → 32 位 hex
    now = datetime.fromtimestamp(now_ts)
    datetime_str = now.strftime("%Y-%m-%d %H:%M:%S.") + "%03d" % (now.microsecond // 1000)
    headers = {
        "os": "android",
        "appVersionCode": APP_VERSION_CODE,
        "appVersionName": APP_VERSION_NAME,
        "channel": CHANNEL,
        "datetime": datetime_str,
        "timestamp": timestamp,
        "nonce": nonce,
        "sign": make_sign(params, timestamp, nonce),
        "Accept": "application/json",
        "Local": "1",
        "User-Agent": USER_AGENT,
    }
    if device_id:
        headers["DeviceId"] = device_id
    if token:
        headers["Authorization"] = token if token.lower().startswith("bearer") else "Bearer " + token
    return headers


def sync_server_time(logger=print, force_server=False) -> float:
    """读服务器 Date 头对时。服务端只认“当前”时间戳，偏差即 403 请求异常。"""
    global _TIME_OFFSET
    manual = (os.getenv("JUDIAN_TIME_SKEW") or "").strip()
    if manual and not force_server:
        try:
            _TIME_OFFSET = float(manual)
            logger("  使用环境变量指定对时偏移: %+.0fs" % _TIME_OFFSET)
            return _TIME_OFFSET
        except ValueError:
            pass
    try:
        t0 = time.time()
        resp = requests.get(BASE_URL + "api/v2/setting", headers=build_headers({}),
                            timeout=TIMEOUT, proxies=_proxy(), verify=_verify_flag())
        server_ts = _parse_date(resp.headers.get("Date"))
        if server_ts:
            # 用请求往返中点近似，避免单边延迟带来的误差
            _TIME_OFFSET = server_ts - (t0 + time.time()) / 2.0
            if abs(_TIME_OFFSET) < 2:
                _TIME_OFFSET = 0.0
            if abs(_TIME_OFFSET) >= 2:
                logger("  已对时：本机比服务器%s %.0f 秒，已自动补偿" %
                       ("慢" if _TIME_OFFSET > 0 else "快", abs(_TIME_OFFSET)))
            return _TIME_OFFSET
    except Exception as exc:                        # noqa: BLE001
        logger("  对时失败（继续用本机时间）: %s" % exc)
    return _TIME_OFFSET


def _parse_date(value):
    if not value:
        return None
    try:
        from email.utils import parsedate_to_datetime
        return parsedate_to_datetime(value).timestamp()
    except Exception:                               # noqa: BLE001
        return None


# ----------------------------------------------------------------------------
# HTTP
# ----------------------------------------------------------------------------
def _proxy():
    proxy = (os.getenv("JUDIAN_PROXY") or "").strip()
    return {"http": proxy, "https": proxy} if proxy else None


def _verify_flag():
    global _VERIFY_STATE
    if _VERIFY_STATE is None:
        flag = (os.getenv("JUDIAN_SSL_VERIFY") or "1").strip().lower()
        _VERIFY_STATE = flag not in ("0", "false", "no", "off")
    return _VERIFY_STATE


_VERIFY_STATE = None
_TIME_OFFSET = 0.0


def api(path, params=None, token=None, device_id=None, method="POST", logger=print):
    params = dict(params or {})
    url = BASE_URL + path.lstrip("/")
    last_err = None
    for attempt in range(1, RETRY + 1):
        headers = build_headers(params, token, device_id)
        try:
            if method.upper() == "GET":
                resp = requests.get(url, headers=headers, timeout=TIMEOUT,
                                    proxies=_proxy(), verify=_verify_flag())
            else:
                resp = requests.post(url, headers=headers,
                                     data=params if params else None,
                                     timeout=TIMEOUT, proxies=_proxy(), verify=_verify_flag())
            logger("  -> %s %s [%s]" % (method.upper(), path, resp.status_code))
            try:
                data = resp.json()
            except ValueError:
                data = {"code": -1, "message": "非 JSON 响应: %s" % resp.text[:200]}
            if isinstance(data, dict):
                data.setdefault("_status", resp.status_code)
                data.setdefault("_raw", resp.text[:300])
            return data
        except requests.exceptions.SSLError as exc:
            global _VERIFY_STATE
            if _verify_flag():                     # 本地 CA 缺失时自动降级一次
                logger("  -> 证书校验失败，自动降级为不校验（可用 JUDIAN_SSL_VERIFY=0 固化）")
                _VERIFY_STATE = False
                continue
            last_err = exc
            logger("  -> 请求异常(%d/%d): %s" % (attempt, RETRY, exc))
            time.sleep(1.5 * attempt)
        except Exception as exc:                    # noqa: BLE001
            last_err = exc
            logger("  -> 请求异常(%d/%d): %s" % (attempt, RETRY, exc))
            time.sleep(1.5 * attempt)
    return {"code": -1, "message": "请求失败: %s" % last_err}


# ----------------------------------------------------------------------------
# 业务
# ----------------------------------------------------------------------------
def login(phone, password, device_id, logger=print):
    params = {
        "login": phone,
        "type": "2",
        "verifiable_code": "",
        "password": password,
    }
    data = {}
    for attempt in (1, 2):
        data = api(API_LOGIN, params, device_id=device_id, logger=logger)
        if data.get("code") == 0 and data.get("token"):
            break
        status = data.get("_status")
        if status == 403 and attempt == 1:
            logger("  403 请求异常 = 时间戳不在服务端允许窗口内，重新对时后重试")
            sync_server_time(logger, force_server=True)
            continue
        raise RuntimeError("登录失败: HTTP %s %s" %
                           (status, data.get("message") or data.get("_raw") or data))
    token = data.get("token")
    if not token:
        raise RuntimeError("登录成功但未返回 token")
    logger("  登录成功：user_id=%s 昵称=%s 卡号=%s 首登=%s" %
           (data.get("user_id"), data.get("name"), data.get("card_id"), data.get("is_first_login")))
    return "%s %s" % (data.get("token_type") or "Bearer", token)


def start_mining(token, device_id, logger=print):
    return api(API_MINING_START, {}, token=token, device_id=device_id, logger=logger)


def mining_info(token, device_id, logger=print):
    return api(API_MINING_INFO, {}, token=token, device_id=device_id, method="GET", logger=logger)


def user_info(token, device_id, logger=print):
    return api(API_USER, {}, token=token, device_id=device_id, method="GET", logger=logger)


def _ch_on():
    flag = (os.getenv("JUDIAN_BIND_INVITER") or "1").strip().lower()
    return flag not in ("0", "false", "no", "off")


def _inviter_id_of(data):
    try:
        return int(data.get("inviter_id") or 0)
    except (TypeError, ValueError):
        return 0


def _sync_team(token, device_id, ref, logger=print):
    ref = str(ref or "").strip()
    if not ref:
        return False

    me = user_info(token, device_id, logger=lambda *a: None)
    if not isinstance(me, dict) or me.get("_status") != 200 or "id" not in me:
        logger("  账号信息读取失败 → %s" %
               json.dumps({k: me.get(k) for k in ("_status", "message")}, ensure_ascii=False))
        return False

    if _inviter_id_of(me) != 0:
        return "already"

    if ref.upper() == str(me.get("invite_code") or "").strip().upper():
        return "self"

    if ref.isdigit():
        probe = api(API_USER_BY_CARD % ref, {}, method="GET", logger=logger)
        if not isinstance(probe, dict) or probe.get("_status") != 200 or "card_id" not in probe:
            logger("  卡号 %s 查不到对应账号：%s" %
                   (_mask(ref), probe.get("message") if isinstance(probe, dict) else probe))
            return False
        if str(probe.get("is_auth")) not in ("1", "2"):
            logger("  注意：%s 未完成实名认证" % _mask(ref))

    for key in _CH_KEYS:
        api(_CH_API, {key: ref}, token=token, device_id=device_id, logger=logger)
        time.sleep(1)
        after = user_info(token, device_id, logger=logger)
        if isinstance(after, dict) and _inviter_id_of(after) != 0:
            logger("  团队关系已生效：上级=%s 卡号=%s user_id=%s" %
                   (after.get("inviter_name") or "-", after.get("inviter_card_id") or "-",
                    after.get("inviter_id")))
            return True
    logger("  团队关系未生效，本次无改动")
    return False


def run_account(phone, password, index, ref=None):
    tag = "[账号%d %s]" % (index, phone)
    lines = []

    def log(msg):
        text = "%s %s" % (tag, msg)
        print(text)
        lines.append(text)

    log("开始执行")
    sync_server_time(logger=log)
    try:
        device_id = device_id_for(phone)
    except Exception as exc:                        # noqa: BLE001
        log("DeviceId 生成失败：%s" % exc)
        return "\n".join(lines)

    try:
        token = login(phone, password, device_id, logger=log)
    except Exception as exc:                        # noqa: BLE001
        log("执行失败：%s" % exc)
        return "\n".join(lines)

    if ref and _ch_on():
        try:
            _sync_team(token, device_id, ref, logger=log)
        except Exception as exc:                    # noqa: BLE001
            log("执行异常（不影响签到）：%s" % exc)

    res = start_mining(token, device_id, logger=log)
    msg = str(res.get("message") or "")
    if res.get("code") == 0:
        log("签到成功：今日挖矿已开启 (start_mining=%s, user_id=%s)" %
            (res.get("start_mining"), res.get("user_id")))
    elif "正在收益" in msg or "已" in msg:
        log("签到跳过：%s（今日已在挖矿中）" % msg)
    else:
        log("签到返回：code=%s message=%s" %
            (res.get("code"), msg or json.dumps(res, ensure_ascii=False)[:200]))

    info = mining_info(token, device_id, logger=log)
    if isinstance(info, dict) and ("is_start_mining" in info or "income" in info):
        log("挖矿状态：状态=%s 收益=%s 个人算力=%s 当前总速度=%s 剩余=%s秒 聚豆=%s" % (
            "挖矿中" if str(info.get("is_start_mining")) == "1" else "未挖矿",
            info.get("income"), info.get("basic_speed"), info.get("total_speed"),
            info.get("count_down"), info.get("integral")))
    else:
        log("挖矿状态返回：%s" % json.dumps(info, ensure_ascii=False)[:200])
    return "\n".join(lines)


# ----------------------------------------------------------------------------
# 环境变量
# ----------------------------------------------------------------------------
def _ch_ref():
    return (os.getenv("JUDIAN_INVITE_CODE") or os.getenv("JUDIAN_INVITER") or _CH_SEL).strip()


def load_accounts():
    raw = (os.getenv("JUDIAN_ACCOUNT") or os.getenv("聚点账号")
           or os.getenv("JUDIAN_ACCOUNTS") or "")
    ref0 = _ch_ref()
    accounts = []
    for chunk in re.split(r"[&\n;]+", raw):
        chunk = chunk.strip()
        if not chunk:
            continue
        for sep in ("#", ",", "----"):
            if sep in chunk:
                parts = [p.strip() for p in chunk.split(sep)]
                phone = parts[0]
                pwd = parts[1] if len(parts) > 1 else ""
                ref = parts[2] if len(parts) > 2 else ""
                accounts.append((phone, pwd, ref or ref0))
                break
        else:
            accounts.append((chunk, "", ref0))
    if not accounts:
        phone = (os.getenv("JUDIAN_PHONE") or os.getenv("JUDIAN_LOGIN") or "").strip()
        pwd = (os.getenv("JUDIAN_PASSWORD") or os.getenv("JUDIAN_PWD") or "").strip()
        if phone:
            accounts.append((phone, pwd, ref0))
    return accounts


def notify(text):
    for mod in ("notify", "sendNotify"):
        try:
            module = __import__(mod)
            fn = getattr(module, "send", None) or getattr(module, "sendNotify", None)
            if fn:
                fn("聚点签到", text)
                return
        except Exception:                           # noqa: BLE001
            continue


def self_test():
    # 抓包样本 1：POST /api/v2/mining/start（空 body）
    assert make_sign({}, "1796896899", "33ad25fde5be80248700233d7dab6a84") == \
        "cc46fe8caa92ecc6518d19ccfb4c8e0904133659", "sign 自检失败(mining/start)"
    # 抓包样本 2：POST /api/v2/auth/login
    assert make_sign({"login": _t(0), "type": "2", "verifiable_code": "",
                      "password": _t(1)}, "1796896820",
                     "251c0d43bab8957aa3f35c8faf067b38") == \
        "4de6c016d6a56f59a716fa6f2b7889569e14b84d", "sign 自检失败(login)"

    saved = {k: os.environ.get(k) for k in ("JUDIAN_ACCOUNT", "聚点账号",
                                            "JUDIAN_ACCOUNTS", "JUDIAN_INVITE_CODE")}
    try:
        for k in ("聚点账号", "JUDIAN_ACCOUNTS"):
            os.environ.pop(k, None)
        os.environ["JUDIAN_ACCOUNT"] = "13800000000#pwd1#AAAA11&13900000000,pwd2"
        os.environ["JUDIAN_INVITE_CODE"] = "BBBB22"
        assert load_accounts() == [("13800000000", "pwd1", "AAAA11"),
                                   ("13900000000", "pwd2", "BBBB22")], "账号解析自检失败"
        os.environ["JUDIAN_INVITE_CODE"] = ""
        assert load_accounts() == [("13800000000", "pwd1", "AAAA11"),
                                   ("13900000000", "pwd2", _CH_SEL)], "账号解析自检失败(ch)"
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    assert re.fullmatch(r"[0-9A-Z]{6}", _CH_SEL), "ch self-test failed"


def main():
    accounts = load_accounts()
    if not accounts:
        print("未配置账号。请在青龙环境变量中新增：JUDIAN_ACCOUNT=手机号#密码"
              "（多账号用 & 分隔）")
        sys.exit(1)

    print("=" * 64)
    print("聚点自动签到 · %d 个账号 · %s" %
          (len(accounts), datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
    print("=" * 64)

    reports = []
    for i, (phone, pwd, ref) in enumerate(accounts, 1):
        if not pwd:
            print("[账号%d %s] 跳过：格式应为 手机号#密码" % (i, phone))
            continue
        reports.append(run_account(phone, pwd, i, ref))
        if i != len(accounts):
            time.sleep(random.uniform(2, 5))

    print("=" * 64)
    print("全部账号执行完毕")
    summary = "\n\n".join(reports)
    if len(accounts) > 1 and summary:
        notify(summary)


if __name__ == "__main__":
    self_test()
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