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
r"""
WorkBuddy 每日积分自动签到 —— 青龙面板版 (纯标准库, 无第三方依赖, 支持多账号)
================================================================================
部署到青龙面板的步骤:
  1) 把本文件上传到青龙的 scripts 目录
  2) 环境变量:WORKBUDDY:
     格式:ACCESS_TOKEN#UID#备注
	   多账号用换行隔开, 例如:
	   eyJxxx.aaa.bbb#u_123456#主号
	   eyJyyy.ccc.ddd#u_654321#小号A
	   eyJzzz.eee.fff#u_111222#小号B

     (ACCESS_TOKEN / UID 在 Windows 本机文件里:
      %LOCALAPPDATA%\CodeBuddyExtension\Data\Public\auth\workbuddy-desktop.info
      的 auth.accessToken 与 account.uid)
  3) 在"定时任务"里新建, 命令填本脚本路径, 定时规则例如: 30 9 * * *


说明:
  - accessToken 是 JWT, 约 60 天有效; 过期后对应账号会报 401, 重新粘贴最新值到
    WORKBUDDY 对应行即可。
  - 签到接口是幂等的(重复跑不重复发), 多账号挂上去不用担心。
"""

import json
import os
import re
import sys
import base64
import datetime
import logging
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, quote

# 青龙环境变量名(在面板"环境变量"里设置)
ENV_MULTI = "WORKBUDDY"                 # 多账号: 每行 ACCESS_TOKEN#UID#备注
ENV_TOKEN = "WORKBUDDY_ACCESS_TOKEN"    # 旧单账号兜底
ENV_UID = "WORKBUDDY_UID"               # 旧单账号兜底
ENV_WXPUSHER_TOKEN = "WXPUSHER_APP_TOKEN"
ENV_WXPUSHER_UID = "WXPUSHER_UID"
ENV_WECOM_WEBHOOK = "WECOM_WEBHOOK"     # 企业微信机器人: 填完整 webhook 地址或只填 key

WXPUSHER_API = "https://wxpusher.zjiecode.com/api/send/message"
WECOM_WEBHOOK_API = "https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key="

# ---------- 日志: 输出到 stdout(青龙会捕获) ----------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
log = logging.getLogger("wb-checkin")


def token_file_candidates():
    env = os.environ
    return [c for c in [
        os.path.join(env.get("LOCALAPPDATA", ""), "CodeBuddyExtension", "Data", "Public", "auth", "workbuddy-desktop.info"),
        os.path.join(env.get("APPDATA", ""), "CodeBuddyExtension", "Data", "Public", "auth", "workbuddy-desktop.info"),
        os.path.expanduser("~/Library/Application Support/CodeBuddyExtension/Data/Public/auth/workbuddy-desktop.info"),
        os.path.expanduser("~/.config/CodeBuddyExtension/Data/Public/auth/workbuddy-desktop.info"),
    ] if c]


ENDPOINT_CHECKIN = "https://copilot.tencent.com/v2/billing/meter/daily-checkin"
ENDPOINT_RESOURCE = "https://copilot.tencent.com/v2/billing/meter/get-user-resource"
RESOURCE_BODY = {"PageNumber": 1, "PageSize": 100, "ProductCode": "p_tcaca", "Status": [0, 3], "OnlyValidPeriod": True}


def clean_remark(remark):
    """备注净化: 防止解析异常把整串 token 挤进备注。含 eyJ/#/过长时提取手机号, 否则截短。"""
    remark = (remark or "").strip()
    if remark and "eyJ" not in remark and "#" not in remark and len(remark) <= 20:
        return remark
    m = re.search(r"1[3-9]\d{9}", remark)
    if m:
        return m.group(0)
    # 没有手机号: 取备注里最后一个短字段兜底
    segs = [s for s in remark.split("#") if s and "eyJ" not in s]
    if segs and len(segs[-1]) <= 20:
        return segs[-1]
    return "账号?"


def parse_account_line(line):
    """解析单行: ACCESS_TOKEN#UID#备注[#REFRESH_TOKEN] -> dict。备注可省略, 可含 '#'(末段 eyJ 开头视为 refreshToken)。"""
    line = (line or "").strip()
    if not line:
        return None
    parts = line.split("#")
    token = parts[0].strip()
    uid = parts[1].strip() if len(parts) > 1 else ""
    rest = [p.strip() for p in parts[2:]]
    refresh = ""
    if rest and rest[-1].startswith("eyJ"):
        refresh = rest.pop()
    remark = clean_remark("#".join(rest))
    if not token or not uid:
        return None
    return {"token": token, "uid": uid, "remark": remark or "(未备注)", "refresh": refresh}


def load_accounts():
    """扫描所有 WORKBUDDY* 环境变量(一个账号一个变量), 兼容旧的多行 WORKBUDDY。返回账号列表。"""
    accounts = []
    seen_tokens = set()

    # 主: 所有 WORKBUDDY 开头的环境变量, 每条一行 ACCESS_TOKEN#UID#备注
    for name in sorted(os.environ.keys()):
        if not name.startswith("WORKBUDDY"):
            continue
        if name in (ENV_TOKEN, ENV_UID):  # 跳过旧兜底变量
            continue
        raw = (os.environ.get(name) or "").strip()
        if not raw:
            continue
        # 青龙对同名多条变量可能用 & 拼接注入: JWT 里不会出现 &, 按此拆回多行
        raw = re.sub(r"&(?=eyJ)", "\n", raw)
        for line in raw.splitlines():
            acc = parse_account_line(line)
            if acc and acc["token"] not in seen_tokens and acc["uid"] not in {a["uid"] for a in accounts}:
                seen_tokens.add(acc["token"])
                acc["src"] = "<env:%s>" % name
                acc["env_name"] = name
                accounts.append(acc)
    if accounts:
        return accounts

    # 兜底 1: 旧单账号环境变量
    token = (os.environ.get(ENV_TOKEN) or "").strip()
    uid = (os.environ.get(ENV_UID) or "").strip()
    if token and uid:
        return [{"token": token, "uid": uid, "remark": "(env单账号)", "src": "<env:%s>" % ENV_TOKEN}]

    # 兜底 2: 本机文件(单账号)
    for p in token_file_candidates():
        if not (p and os.path.isfile(p)):
            continue
        try:
            with open(p, "r", encoding="utf-8") as f:
                data = json.load(f)
            auth = data.get("auth", {}) or {}
            t = auth.get("accessToken")
            u = (data.get("account", {}) or {}).get("uid")
            if t and u:
                return [{"token": t, "uid": u, "remark": "(本机文件)", "src": p}]
        except Exception as e:
            log.warning("读取令牌文件失败 %s: %s", p, e)
    return []


def decode_exp(token):
    """从 JWT 解析 exp 字段, 失败返回 None。"""
    try:
        part = token.split(".")[1]
        part += "=" * (-len(part) % 4)
        payload = json.loads(base64.urlsafe_b64decode(part).decode("utf-8", "replace"))
        return payload.get("exp")
    except Exception:
        return None


# ---------- refreshToken 自动续期 ----------
ENDPOINT_REFRESH = "https://copilot.tencent.com/v2/plugin/auth/token/refresh"
ENV_QL_URL = "QL_URL"
ENV_QL_ID = "QL_CLIENT_ID"
ENV_QL_SECRET = "QL_CLIENT_SECRET"
RENEW_THRESHOLD = 14 * 86400  # 距到期不足 14 天就续期


def api_refresh_token(refresh_token):
    """用 refreshToken 换新凭证, 返回 {code, data:{token/refreshToken...}} 或 {code:-1}。"""
    req = Request(ENDPOINT_REFRESH, data=b"{}",
                  headers={"X-Refresh-Token": refresh_token, "Content-Type": "application/json",
                           "User-Agent": "WorkBuddyCheckin/1.4-ql"}, method="POST")
    try:
        with urlopen(req, timeout=25) as resp:
            return json.loads(resp.read().decode("utf-8", "replace"))
    except Exception as e:
        return {"code": -1, "msg": str(e)}


def ql_api(path, ql_token=None, method="GET", body=None, form=False):
    base = (os.environ.get(ENV_QL_URL) or "").strip().rstrip("/")
    cid = (os.environ.get(ENV_QL_ID) or "").strip()
    csec = (os.environ.get(ENV_QL_SECRET) or "").strip()
    if not base or not cid or not csec:
        return None
    headers = {"User-Agent": "WorkBuddyCheckin/1.4-ql"}
    data = None
    if ql_token:
        headers["Authorization"] = "Bearer " + ql_token
    if body is not None:
        if form:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
            data = urlencode(body).encode("utf-8")
        else:
            headers["Content-Type"] = "application/json"
            data = json.dumps(body).encode("utf-8")
    req = Request(base + path, data=data, headers=headers, method=method)
    try:
        with urlopen(req, timeout=25) as resp:
            return json.loads(resp.read().decode("utf-8", "replace"))
    except Exception as e:
        log.warning("青龙 API %s 失败: %s", path, e)
        return None


def ql_get_token():
    base = (os.environ.get(ENV_QL_URL) or "").strip().rstrip("/")
    cid = (os.environ.get(ENV_QL_ID) or "").strip()
    csec = (os.environ.get(ENV_QL_SECRET) or "").strip()
    if not base or not cid or not csec:
        return None
    rj = ql_api("/open/auth/token?client_id=%s&client_secret=%s" % (quote(cid), quote(csec)))
    if not rj or not rj.get("data") or not rj["data"].get("token"):
        return None
    return rj["data"]["token"]


def ql_writeback_env(env_name, uid, new_token, new_refresh, remark):
    """把续期后的新凭证写回青龙环境变量(按 uid 匹配替换该行)。"""
    qt = ql_get_token()
    if not qt:
        return False, "青龙 API 未配置(需要 %s/%s/%s 环境变量)" % (ENV_QL_URL, ENV_QL_ID, ENV_QL_SECRET)
    rj = ql_api("/open/envs?searchValue=%s" % quote(env_name), qt)
    envs = [e for e in (rj.get("data") or []) if e.get("name") == env_name] if rj else []
    if not envs:
        return False, "找不到环境变量 %s" % env_name
    new_line = new_token + "#" + uid + "#" + remark + (("#" + new_refresh) if new_refresh else "")
    # 变量名统一 WORKBUDDY 后同名可能有多条(一个账号一条): 找到含该 uid 的那条回写
    e0 = None
    for e in envs:
        for ln in (e.get("value") or "").splitlines():
            if (ln.split("#")[1:2] or [""])[0].strip() == uid:
                e0 = e
                break
        if e0:
            break
    if e0 is None:
        # uid 不在现有变量里: 追加到第一条
        e0 = envs[0]
        lines = [ln for ln in (e0.get("value") or "").splitlines() if ln.strip()] + [new_line]
    else:
        lines = [new_line if (ln.split("#")[1:2] or [""])[0].strip() == uid else ln
                 for ln in (e0.get("value") or "").splitlines()] or [new_line]
    rj2 = ql_api("/open/envs", qt, method="PUT",
                 body={"id": str(e0["id"]), "name": env_name, "value": "\n".join(lines),
                       "remarks": e0.get("remarks") or remark}, form=True)
    if not rj2 or rj2.get("code") not in (0, 200):
        return False, "写入失败: %s" % json.dumps(rj2 or {}, ensure_ascii=False)[:150]
    return True, "已回写 %s" % env_name


def try_renew(acc, reason=""):
    """尝试用 refreshToken 续期 acc 里的 token。成功则回写环境变量并更新 acc。"""
    refresh = (acc.get("refresh") or "").strip()
    if not refresh:
        return False, "无 refreshToken"
    rj = api_refresh_token(refresh)
    if rj.get("code") != 0 or not rj.get("data"):
        return False, "续期接口失败: %s" % (rj.get("msg") or json.dumps(rj)[:120])
    d = rj["data"]
    nt = str(d.get("token") or d.get("access_token") or d.get("accessToken") or "").strip()
    if not nt:
        return False, "续期响应缺 token"
    nrt = str(d.get("refreshToken") or d.get("refresh_token") or "").strip() or refresh
    exp = decode_exp(nt)
    log.info("账号[%s] refreshToken 续期成功(%s), 新令牌到期 %s", acc["remark"], reason,
             datetime.datetime.fromtimestamp(exp) if exp else "?")
    acc["token"] = nt
    acc["refresh"] = nrt
    ok, msg = ql_writeback_env(acc.get("env_name", ""), acc["uid"], nt, nrt, acc["remark"])
    log.info("账号[%s] 续期回写: %s", acc["remark"], msg)
    return True, "续期成功" + (", " + msg if msg else "")


def wxpusher_send(title, content, log_cb=None):
    app_token = (os.environ.get(ENV_WXPUSHER_TOKEN) or "").strip()
    uid = (os.environ.get(ENV_WXPUSHER_UID) or "").strip()
    if not app_token or not uid:
        if log_cb:
            log_cb("WxPusher 未配置(无 %s/%s 环境变量), 跳过" % (ENV_WXPUSHER_TOKEN, ENV_WXPUSHER_UID))
        return False
    try:
        html = content.replace("\n", "<br>")
        payload = {
            "appToken": app_token,
            "uids": [uid],
            "topicIds": [],
            "summary": title,
            "content": html,
            "contentType": 1,
            "verifyPay": False,
        }
        req = Request(WXPUSHER_API, data=json.dumps(payload).encode("utf-8"),
                      headers={"Content-Type": "application/json;charset=utf-8"}, method="POST")
        with urlopen(req, timeout=10) as resp:
            rj = json.loads(resp.read().decode("utf-8", "replace"))
        if rj.get("code") == 1000:
            if log_cb:
                log_cb("WxPusher 通知发送成功")
            return True
        if log_cb:
            log_cb("WxPusher 返回异常: %s" % rj.get("msg"))
        return False
    except Exception as e:
        if log_cb:
            log_cb("WxPusher 通知失败: %s" % e)
        return False


def wecom_send(title, content, log_cb=None):
    """企业微信群机器人推送: 优先 WECOM_WEBHOOK(完整 webhook 或纯 key), 其次青龙内置 QYWX_KEY。"""
    def _cb(m):
        if log_cb:
            log_cb(m)
    raw = (os.environ.get(ENV_WECOM_WEBHOOK) or "").strip()
    if raw:
        key = raw.split("key=")[-1].split("&")[0].strip()
    else:
        key = (os.environ.get("QYWX_KEY") or "").strip()  # 青龙 config.sh 里配的企业微信机器人
    if not key:
        _cb("未配置 %s 或 QYWX_KEY(企业微信机器人), 跳过" % ENV_WECOM_WEBHOOK)
        return False
    payload = {
        "msgtype": "text",
        "text": {"content": ("%s\n%s" % (title, content))[:1900]},
    }
    req = Request(WECOM_WEBHOOK_API + key, data=json.dumps(payload).encode("utf-8"),
                  headers={"Content-Type": "application/json;charset=utf-8"}, method="POST")
    try:
        with urlopen(req, timeout=15) as resp:
            rj = json.loads(resp.read().decode("utf-8", "replace"))
        if rj.get("errcode") == 0:
            _cb("企业微信机器人推送成功")
            return True
        _cb("企业微信返回异常: %s" % json.dumps(rj, ensure_ascii=False)[:150])
        return False
    except Exception as e:
        _cb("企业微信推送失败: %s" % e)
        return False


def ql_notify(title, content):
    """通知优先级: 企业微信机器人 > 青龙内置通知(sendNotify/notify.py) > WxPusher。"""
    notified = wecom_send(title, content, log_cb=lambda m: log.info("[通知] %s", m))
    if notified:
        return

    # 脚本在子目录里, notify.py/sendNotify 在 scripts 根目录: 先补进 sys.path 再导入
    here = os.path.dirname(os.path.abspath(__file__))
    for extra in (os.path.dirname(here), "/ql/data/scripts"):
        if extra and extra not in sys.path and os.path.isdir(extra):
            sys.path.insert(0, extra)

    # 1) 青龙默认通知模块 sendNotify(底层 sendNotify.js)
    if not notified:
        try:
            from sendNotify import sendNotify as _SN
            try:
                _SN().send(title, content)
            except Exception:
                _SN.send(title, content)
            notified = True
        except Exception:
            pass

    # 2) 青龙默认通知模块 notify.py
    if not notified:
        try:
            from notify import send_notify
            send_notify(title, content)
            notified = True
        except Exception:
            pass
    if not notified:
        try:
            from notify import send
            send(title, content)
            notified = True
        except Exception:
            pass

    # 3) 兜底 WxPusher
    if not notified:
        wxpusher_send(title, content, log_cb=lambda m: log.info("[通知] %s", m))
    else:
        log.info("[通知] 已通过青龙内置推送")


def post_json(url, token, uid, body_obj=None):
    data = b"{}" if body_obj is None else json.dumps(body_obj).encode("utf-8")
    headers = {
        "Authorization": "Bearer " + token,
        "Content-Type": "application/json",
        "X-User-Id": uid,
        "User-Agent": "WorkBuddyCheckin/1.4-ql",
    }
    req = Request(url, data=data, headers=headers, method="POST")
    try:
        with urlopen(req, timeout=25) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")
    except URLError as e:
        return 0, "URLError: %s" % e


def parse_result(status, body):
    code = None
    msg = ""
    awarded = None
    streak = None
    try:
        obj = json.loads(body)
        code = obj.get("code")
        msg = obj.get("msg") or obj.get("message") or ""
        data = obj.get("data") or {}
        if isinstance(data, dict):
            if data.get("credit") is not None:
                try:
                    awarded = int(data.get("credit"))
                except Exception:
                    awarded = None
            if data.get("streak_days") is not None:
                try:
                    streak = int(data.get("streak_days"))
                except Exception:
                    streak = None
    except Exception:
        pass

    if status == 200 and code in (0, None):
        extra = (" (连续 %d 天)" % streak) if streak is not None else ""
        return True, False, "签到成功" + extra + ((" | " + msg) if msg else ""), awarded, streak
    if code == 10001 or ("已签到" in body) or ("already" in body.lower()):
        return True, True, "今日已签到(幂等命中)" + ((" | code=%s" % code) if code is not None else ""), 0, streak
    if status == 401:
        return False, False, "令牌失效(401), 请在青龙环境变量 %s 对应行更新令牌" % ENV_MULTI, None, None
    return False, False, "签到失败 status=%s code=%s msg=%s" % (status, code, msg), None, None


def query_balance(token, uid):
    status, body = post_json(ENDPOINT_RESOURCE, token, uid, RESOURCE_BODY)
    if status != 200:
        return None, None
    try:
        obj = json.loads(body)
        accts = (obj.get("data", {}) or {}).get("Response", {}) or {}
        accts = (accts.get("Data", {}) or {}).get("Accounts", []) or []
        total = 0.0
        for a in accts:
            v = a.get("CycleCapacityRemainPrecise")
            if v is None:
                v = a.get("CycleCapacityRemain")
            if v is None:
                v = a.get("CapacityRemainPrecise")
            if v is None:
                v = a.get("CapacityRemain")
            try:
                total += float(v)
            except (TypeError, ValueError):
                pass
        return int(round(total)), obj
    except Exception:
        return None, None


def fmt_credits(v):
    return "—" if v is None else str(v)


def run_account(acc, dry):
    """处理单个账号, 返回汇总字典(含备注与积分信息)。"""
    remark = acc["remark"]
    token = acc["token"]
    uid = acc["uid"]
    src = acc["src"]

    exp = decode_exp(token)
    if exp:
        remain = datetime.datetime.fromtimestamp(exp) - datetime.datetime.now()
        log.info("账号[%s] 已加载登录态(来源 %s, uid=%s, 令牌剩余 ~%s)", remark, src, uid, remain)
    else:
        log.info("账号[%s] 已加载登录态(来源 %s, uid=%s)", remark, src, uid)

    # 到期前自动续期 (refreshToken 由 Token 工具写入变量第 4 段)
    if not dry and acc.get("refresh"):
        if (not exp) or (exp - datetime.datetime.now().timestamp() < RENEW_THRESHOLD):
            ok_r, msg_r = try_renew(acc, reason="距到期不足14天")
            if ok_r:
                token, uid = acc["token"], acc["uid"]
                exp = decode_exp(token)
            else:
                log.warning("账号[%s] 预续期失败: %s", remark, msg_r)

    if dry:
        log.info("账号[%s] [dry-run] 跳过实际请求", remark)
        return {"remark": remark, "ok": None, "dry": True,
                "msg": "[dry-run] 未执行", "before": None, "after": None, "gained": None,
                "exp": fmt_exp(exp), "days": exp_days(exp)}

    before, _ = query_balance(token, uid)
    if before is None:
        log.warning("账号[%s] 签到前总积分查询失败(接口无响应), 仍继续执行签到", remark)
    else:
        log.info("账号[%s] 签到前总积分: %s", remark, fmt_credits(before))

    status, body = post_json(ENDPOINT_CHECKIN, token, uid)
    # 令牌失效: 有 refreshToken 则续期后重试一次
    if status == 401 and not dry and acc.get("refresh"):
        log.warning("账号[%s] 令牌失效(401), 尝试 refreshToken 续期后重试", remark)
        ok_r, msg_r = try_renew(acc, reason="签到401")
        if ok_r:
            token, uid = acc["token"], acc["uid"]
            status, body = post_json(ENDPOINT_CHECKIN, token, uid)
        else:
            log.warning("账号[%s] 续期失败: %s", remark, msg_r)
    ok, already, msg, awarded, streak = parse_result(status, body)
    log.info("账号[%s] 签到接口返回: %s", remark, msg)

    after, _ = query_balance(token, uid)
    if after is None:
        log.warning("账号[%s] 签到后总积分查询失败(接口无响应)", remark)
    else:
        log.info("账号[%s] 签到后总积分: %s", remark, fmt_credits(after))

    if awarded is not None:
        gained = awarded
    elif before is not None and after is not None:
        gained = after - before
    else:
        gained = None

    if ok:
        log.info("账号[%s] ✅ %s", remark, msg)
    else:
        log.error("账号[%s] ❌ %s | 响应: %s", remark, msg, body[:300])

    exp_final = decode_exp(token)
    return {"remark": remark, "ok": ok, "dry": False, "msg": msg,
            "before": before, "after": after, "gained": gained,
            "exp": fmt_exp(exp_final), "days": exp_days(exp_final)}


def exp_days(exp):
    """令牌剩余天数(int), 解析失败返回 None。"""
    if not exp:
        return None
    try:
        return int((datetime.datetime.fromtimestamp(exp) - datetime.datetime.now()).total_seconds() // 86400)
    except Exception:
        return None


def fmt_exp(exp):
    """令牌到期时间显示: 2027-01-11 22:31 (剩27天), 解析失败返回 未知。"""
    if not exp:
        return "未知"
    dt = datetime.datetime.fromtimestamp(exp)
    days = int((dt - datetime.datetime.now()).total_seconds() // 86400)
    return "%s (剩%d天)" % (dt.strftime("%Y-%m-%d %H:%M"), days)


def main():
    dry = "--dry-run" in sys.argv
    no_notify = "--no-notify" in sys.argv
    accounts = load_accounts()
    if not accounts:
        log.error("未找到任何登录态: 请在青龙环境变量设置 %s (每行 ACCESS_TOKEN#UID#备注), "
                  "或设置旧变量 %s/%s, 或确保本机 workbuddy-desktop.info 存在。",
                  ENV_MULTI, ENV_TOKEN, ENV_UID)
        return 2

    log.info("共加载 %d 个账号, 开始签到%s", len(accounts), " [dry-run]" if dry else "")
    results = [run_account(acc, dry) for acc in accounts]

    # 汇总
    ok_count = sum(1 for r in results if r.get("ok") is True)
    fail_count = sum(1 for r in results if r.get("ok") is False)
    dry_count = sum(1 for r in results if r.get("dry"))

    date_str = datetime.date.today().strftime("%Y-%m-%d")
    if dry:
        status_line = "WorkBuddy 签到 [dry-run]"
    elif fail_count == 0:
        status_line = "WorkBuddy 签到成功 (%d/%d)" % (ok_count, len(results))
    else:
        status_line = "WorkBuddy 签到 %d成功 %d失败 (%d/%d)" % (ok_count, fail_count, ok_count, len(results))

    # 精简推送: 标题放日期+汇总, 内容每个账号一行 (✅ 手机号 已签到积分 剩N天)
    title = "📅 %s\n%s" % (date_str, status_line)
    lines = []
    for r in results:
        remark = r["remark"]
        if r.get("dry"):
            lines.append("⏸ %s [dry-run]" % remark)
            continue
        if r["ok"]:
            after = r["after"] if r["after"] is not None else "?"
            days = r.get("days")
            day_s = "剩%d天" % days if days is not None else ""
            lines.append(("✅ %s 已签到%s %s" % (remark, after, day_s)).rstrip())
        else:
            lines.append("❌ %s 失败: %s" % (remark, r["msg"]))
    content = "\n".join(lines)
    log.info("已生成通知内容(%d 个账号)", len(results))

    if not no_notify:
        ql_notify(title, content)
    else:
        log.info("已指定 --no-notify, 跳过推送")

    # 退出码: 有真实失败则非 0(仅 dry-run 视为成功)
    if dry:
        return 0
    return 0 if fail_count == 0 else 1


if __name__ == "__main__":
    sys.exit(main())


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