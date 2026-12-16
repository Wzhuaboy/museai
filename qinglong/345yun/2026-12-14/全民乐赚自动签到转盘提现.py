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
======================================================================
 全民乐赚 每日任务合集（签到 + 红果托管 + 提现 + 钻石兑换现金 + 幸运转盘）
 青龙面板单脚本版，依赖：requests（青龙镜像自带，无需额外安装）by玉

 接口来源：安卓 APP v1.0.4（uni-app 包内 app-service.js），
 均用无凭据请求验证过路径与 Bearer 鉴权（未登录返回 401）。

 执行内容（同一账号只登录一次，串行执行，互不影响）：
   1. 每日签到：GET /api/user/checkin -> GET /api/user/checkin/ad-ticket
                -> POST /api/user/checkin {ad_ticket}
   2. 红果托管：GET /api/user/bound-accounts -> POST .../{id}/start
                只启动 status=approved 且 work_status=paused 的账号（只启动，不提现）。
   3. 幸运转盘：浏览项目做任务（browse-start/interact/finish）领抽奖次数
                -> POST /api/user/lottery/draw 逐次抽奖。
   4. 钻石兑换：GET /api/user/diamond/wallet
                -> POST /api/user/diamond/exchange/cash {diamonds}
                兑换前检查收款账号与今日提现次数；只兑换，不提现。
   5. 提现（最后执行）：
                GET /api/user/withdraw-methods
                GET /api/user/withdrawals?source=hosting / commission
                POST /api/user/withdrawals {amount, method_code, source}
                托管收益 source=hosting，钻石兑换现金 source=commission；
                只使用已绑定的收款方式，提交后平台人工审核。

 环境变量（账号配置与旧脚本兼容）：
   QM_ACCOUNT + QM_PASSWORD   单账号，手机号 + 密码
   QM_ACCOUNTS                多账号，每行一个：账号----密码
   QM_TOKEN                   已有 token（仅单账号，优先使用，过期回退密码登录）

   总开关：
   QM_CHECKIN                 签到开关，默认 1
   QM_HOST                    红果托管开关，默认 1（提现由 QM_WITHDRAW 控制，最后执行）
   QM_DIAMOND                 钻石兑换开关，默认 1（提现由 QM_DIAMOND_WITHDRAW 控制，最后执行）
   QM_LOTTERY                 幸运转盘开关，默认 1

   红果托管：
   QM_START                   是否启动托管，默认 1
   QM_WITHDRAW                托管收益提现金额，默认 0.5；设 0 不提现（所有任务后执行）
   QM_WITHDRAW_SOURCE         托管提现来源，默认 hosting

   钻石兑换现金/提现：
   QM_DIAMOND_CASH            兑换金额（元），默认 1.0（平台最小兑换额）
   QM_DIAMOND_WITHDRAW        兑换后提现金额，默认 0.5；设 0 只兑换（所有任务后执行）
   QM_DIAMOND_EXCHANGE_ALL    是否把可用钻石全部兑换，默认 0
   QM_DIAMOND_FORCE_EXCHANGE  今日提现次数用完仍兑换，默认 0（避免现金滞留）

   幸运转盘：
   QM_LOTTERY_BROWSE          是否做浏览任务，默认 1
   QM_LOTTERY_DRAW            是否抽奖，默认 1
   QM_LOTTERY_MAX_BROWSE      单账号最多浏览几次，默认 0（跟随平台剩余，上限 10）
   QM_LOTTERY_MAX_DRAW        单账号最多抽几次，默认 30
   QM_LOTTERY_WAIT_SCALE      浏览等待系数，默认 1.0（不建议低于 1）
   QM_LOTTERY_UNLOCK          是否真实解锁联系方式，默认 0

   通用：
   QM_TIMEOUT / QM_RETRY / QM_GAP   默认 20 / 2 / 4
   QM_UA                      自定义 User-Agent

 注意：
   - 提现是资金操作，提交后平台人工审核，可能因实名/等级/风控/次数被拒；
     失败原因会原样输出。建议先用小号验证。
   - 浏览任务在 APP 内要求「浏览满 N 秒并查看联系方式」。脚本默认只记录互动，
     不真正解锁联系方式（QM_LOTTERY_UNLOCK=0），属模拟任务行为，可能违反平台
     规则或触发风控。
   - 已浏览项目按账号+日期记录在脚本目录 .quanmin_lottery_state.json。

 青龙定时：0 8 * * *   task quanmin_daily.py
======================================================================
"""

import hashlib
import json
import math
import os
import random
import re
import sys
import time
from datetime import datetime

try:
    import requests
except ImportError:
    print("[!] 缺少 requests 依赖，请在青龙面板「依赖管理 → Python依赖」里安装 requests")
    sys.exit(1)

BASE_URL = "https://kk.quanmin.asia/api"
USER_AGENT = os.getenv("QM_UA") or (
    "Mozilla/5.0 (Linux; Android 13; Pixel 6) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36"
)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(SCRIPT_DIR, ".quanmin_lottery_state.json")


def _env_num(key, default, cast):
    try:
        return cast(os.getenv(key) or default)
    except (TypeError, ValueError):
        return cast(default)


TIMEOUT = _env_num("QM_TIMEOUT", 20, int)
RETRY = max(0, _env_num("QM_RETRY", 2, int))
GAP = max(0.0, _env_num("QM_GAP", 4, float))

CHECKIN_ENABLED = _env_num("QM_CHECKIN", 1, int) != 0
HOST_ENABLED = _env_num("QM_HOST", 1, int) != 0
DIAMOND_ENABLED = _env_num("QM_DIAMOND", 1, int) != 0
LOTTERY_ENABLED = _env_num("QM_LOTTERY", 1, int) != 0

DIAMOND_CASH_AMOUNT = max(0.0, _env_num("QM_DIAMOND_CASH", 1.0, float))
DIAMOND_WITHDRAW_AMOUNT = max(0.0, _env_num("QM_DIAMOND_WITHDRAW", 0.5, float))
DIAMOND_EXCHANGE_ALL = _env_num("QM_DIAMOND_EXCHANGE_ALL", 0, int) != 0
DIAMOND_FORCE_EXCHANGE = _env_num("QM_DIAMOND_FORCE_EXCHANGE", 0, int) != 0

START_ENABLED = _env_num("QM_START", 1, int) != 0
WITHDRAW_AMOUNT = max(0.0, _env_num("QM_WITHDRAW", 0.5, float))
WITHDRAW_SOURCE = (os.getenv("QM_WITHDRAW_SOURCE") or "hosting").strip() or "hosting"

BROWSE_ENABLED = _env_num("QM_LOTTERY_BROWSE", 1, int) != 0
DRAW_ENABLED = _env_num("QM_LOTTERY_DRAW", 1, int) != 0
MAX_BROWSE = max(0, _env_num("QM_LOTTERY_MAX_BROWSE", 0, int))
MAX_DRAW = max(0, _env_num("QM_LOTTERY_MAX_DRAW", 30, int))
WAIT_SCALE = max(0.0, _env_num("QM_LOTTERY_WAIT_SCALE", 1.0, float))
UNLOCK_CONTACTS = _env_num("QM_LOTTERY_UNLOCK", 0, int) != 0


class ApiError(Exception):
    """接口返回非 0 code、网络异常或响应格式异常"""


class AuthError(ApiError):
    """登录态失效（HTTP 401 / code 401）"""


def log(message):
    print(f"[{datetime.now():%Y-%m-%d %H:%M:%S}] {message}", flush=True)


def mask_account(account):
    account = str(account or "")
    if len(account) <= 7:
        return account[:2] + "***"
    return account[:3] + "****" + account[-4:]


def make_device_id(account):
    digest = hashlib.sha256(str(account).encode("utf-8")).hexdigest()
    return "d" + digest[:16]


def call(session, method, path, token=None, payload=None, device_id=""):
    url = BASE_URL + path
    headers = {
        "Accept": "application/json",
        "Content-Type": "application/json",
        "User-Agent": USER_AGENT,
        "X-Device-Id": device_id,
    }
    if token:
        headers["Authorization"] = "Bearer " + token
    kwargs = {"headers": headers, "timeout": TIMEOUT}
    if payload is not None:
        kwargs["json"] = payload

    last_error = "请求失败"
    resp = None
    for attempt in range(RETRY + 1):
        try:
            resp = session.request(method, url, **kwargs)
        except requests.RequestException as exc:
            last_error = f"网络异常（{exc.__class__.__name__}）"
        else:
            if resp.status_code < 500:
                break
            last_error = f"HTTP {resp.status_code}"
        if attempt < RETRY:
            time.sleep(2 + random.uniform(0, 2))
    else:
        raise ApiError(last_error)

    try:
        body = resp.json()
    except ValueError:
        raise ApiError(f"HTTP {resp.status_code} 返回非 JSON 内容")

    code = body.get("code")
    message = str(body.get("message") or f"HTTP {resp.status_code}")
    if code == 0:
        return body.get("data") or {}
    if resp.status_code == 401 or str(code) == "401":
        raise AuthError(message)
    raise ApiError(message)


def login(session, account, password, device_id):
    data = call(
        session,
        "POST",
        "/auth/login",
        payload={"account": account, "password": password},
        device_id=device_id,
    )
    token = str(data.get("token") or "")
    if not token:
        raise ApiError("登录响应缺少 token")
    return token


def _balance_tail(info):
    parts = []
    if info.get("star_coin") is not None:
        parts.append(f"当前星币 {info.get('star_coin')}")
    if info.get("streak") is not None:
        parts.append(f"连续 {info.get('streak')} 天")
    return "，" + "，".join(parts) if parts else ""


# ==================== 1. 每日签到 ====================

def checkin(session, token, device_id):
    lines = []
    info = call(session, "GET", "/user/checkin", token=token, device_id=device_id)
    if info.get("checked_today"):
        return [f"今日已签到{_balance_tail(info)}"]

    ticket = ""
    try:
        ad = call(session, "GET", "/user/checkin/ad-ticket", token=token, device_id=device_id)
        ticket = str(ad.get("ticket") or "")
        if ad.get("sdk_ready"):
            lines.append("服务端启用了广告校验，使用下发票据提交")
    except AuthError:
        raise
    except ApiError as exc:
        lines.append(f"获取广告票据失败（{exc}），按无票据继续")

    result = call(
        session,
        "POST",
        "/user/checkin",
        token=token,
        payload={"ad_ticket": ticket},
        device_id=device_id,
    )
    reward = str(result.get("reward_text") or "签到成功")
    new_info = result.get("info") or {}
    lines.append(f"{reward}{_balance_tail(new_info)}")
    return lines


# ==================== 2. 红果托管 ====================

def list_bound_accounts(session, token, device_id):
    data = call(session, "GET", "/user/bound-accounts", token=token, device_id=device_id)
    return data.get("list") or []


def start_hosting(session, token, device_id):
    lines = []
    accounts = list_bound_accounts(session, token, device_id)
    if not accounts:
        return ["未绑定红果短剧账号，跳过启动"]

    approved = [a for a in accounts if a.get("status") == "approved"]
    if not approved:
        return ["没有审核通过的账号，跳过启动"]

    paused = [a for a in approved if (a.get("work_status") or "working") == "paused"]
    if not paused:
        return [f"{len(approved)} 个已绑定账号均在托管中，无需启动"]

    started = 0
    for item in paused:
        account_id = item.get("id")
        name = mask_account(item.get("account"))
        if account_id is None:
            lines.append(f"{name}：缺少 id，跳过")
            continue
        try:
            call(
                session,
                "POST",
                f"/user/bound-accounts/{account_id}/start",
                token=token,
                payload={},
                device_id=device_id,
            )
            started += 1
            lines.append(f"{name}：已启动托管")
        except AuthError:
            raise
        except ApiError as exc:
            lines.append(f"{name}：启动失败 - {exc}")

    if started:
        time.sleep(3 + random.uniform(0, 1.5))
        try:
            refreshed = {a.get("id"): a for a in list_bound_accounts(session, token, device_id)}
            for item in paused:
                current = refreshed.get(item.get("id")) or {}
                if (current.get("work_status") or "working") != "paused":
                    lines.append(f"{mask_account(item.get('account'))}：状态已更新为托管中")
        except (ApiError, AuthError):
            pass
    return lines


def pick_withdraw_method(session, token, device_id):
    data = call(session, "GET", "/user/withdraw-methods", token=token, device_id=device_id)
    methods = data.get("list") or []
    default_code = str(data.get("default_code") or "")
    bound = [m for m in methods if m.get("bound")]
    if not bound:
        raise ApiError("没有已绑定的收款账号，请先在 APP「收益提现 → 收款账号」绑定")
    chosen = next((m for m in bound if str(m.get("code")) == default_code), bound[0])
    return str(chosen.get("code") or ""), str((chosen.get("bound") or {}).get("target") or "")


def withdraw_from(session, token, device_id, source, amount_wanted):
    code, target = pick_withdraw_method(session, token, device_id)
    summary = call(
        session,
        "GET",
        f"/user/withdrawals?page=1&page_size=1&source={source}",
        token=token,
        device_id=device_id,
    )
    try:
        withdrawable = float(summary.get("withdrawable") or 0)
    except (TypeError, ValueError):
        withdrawable = 0.0
    try:
        min_amount = float(summary.get("min_amount") or 0.5)
    except (TypeError, ValueError):
        min_amount = 0.5
    daily_times = int(summary.get("daily_times") or 0)
    today_times = int(summary.get("today_times") or 0)
    try:
        limit_left = int(summary.get("today_limit_left"))
    except (TypeError, ValueError):
        limit_left = -1

    if daily_times > 0 and today_times >= daily_times:
        return [f"今日提现次数已用完（{today_times}/{daily_times}），跳过"]
    if withdrawable < min_amount:
        return [f"可提现 ¥{withdrawable:.2f}，低于最低 ¥{min_amount:.2f}，跳过"]

    amount = min(amount_wanted, withdrawable)
    if limit_left >= 0:
        amount = min(amount, float(limit_left))
    amount = round(amount, 2)
    if amount < min_amount:
        return [f"今日剩余额度 ¥{max(amount, 0):.2f}，低于最低 ¥{min_amount:.2f}，跳过"]

    result = call(
        session,
        "POST",
        "/user/withdrawals",
        token=token,
        payload={"amount": amount, "method_code": code, "source": source},
        device_id=device_id,
    )
    new_summary = result.get("summary") or {}
    try:
        left = float(new_summary.get("withdrawable", withdrawable - amount))
    except (TypeError, ValueError):
        left = withdrawable - amount
    dest = f"到{target}" if target else "到已绑定收款账号"
    return [f"已提交提现 ¥{amount:.2f}（{dest}，来源 {source}），剩余可提 ¥{left:.2f}，等待审核"]


def withdraw(session, token, device_id):
    return withdraw_from(session, token, device_id, WITHDRAW_SOURCE, WITHDRAW_AMOUNT)


def hosting(session, token, device_id):
    lines = []
    if START_ENABLED:
        lines.extend(start_hosting(session, token, device_id))
    return lines


# ==================== 4. 钻石兑换 ====================

def diamond_cash(session, token, device_id):
    lines = []
    wallet = call(session, "GET", "/user/diamond/wallet", token=token, device_id=device_id)
    try:
        rate = int(wallet.get("cash_rate") or 100)
    except (TypeError, ValueError):
        rate = 100
    try:
        diamond = int(wallet.get("diamond") or 0)
    except (TypeError, ValueError):
        diamond = 0
    exchange_enabled = bool(wallet.get("exchange_enabled"))

    # 没有已绑定收款账号时不兑换，避免钻石变成无法提现的余额
    try:
        pick_withdraw_method(session, token, device_id)
    except AuthError:
        raise
    except ApiError as exc:
        return [f"未兑换：{exc}"]

    summary = call(
        session,
        "GET",
        "/user/withdrawals?page=1&page_size=1&source=commission",
        token=token,
        device_id=device_id,
    )
    daily_times = int(summary.get("daily_times") or 0)
    today_times = int(summary.get("today_times") or 0)

    if not exchange_enabled:
        lines.append("钻石兑换未开放，跳过兑换")
    elif DIAMOND_CASH_AMOUNT <= 0 and not DIAMOND_EXCHANGE_ALL:
        lines.append("兑换金额为 0，跳过兑换（仅提现现有佣金余额）")
    elif diamond < rate:
        lines.append(f"钻石 {diamond}，不足最低兑换 {rate}，跳过")
    elif daily_times > 0 and today_times >= daily_times and not DIAMOND_FORCE_EXCHANGE:
        lines.append(f"今日提现次数已用完（{today_times}/{daily_times}），暂不兑换钻石")
    else:
        if DIAMOND_EXCHANGE_ALL:
            qty = diamond
        else:
            qty = int(math.ceil(DIAMOND_CASH_AMOUNT * rate))
            qty = max(qty, rate)
            qty = min(qty, diamond)
        if qty < rate:
            lines.append(f"钻石 {diamond}，不足最低兑换 {rate}，跳过")
        else:
            try:
                result = call(
                    session,
                    "POST",
                    "/user/diamond/exchange/cash",
                    token=token,
                    payload={"diamonds": qty},
                    device_id=device_id,
                )
                cash = qty / rate
                left = result.get("diamond")
                suffix = f"，剩余钻石 {left}" if left is not None else ""
                lines.append(f"已用 {qty} 钻石兑换 ¥{cash:.2f}{suffix}")
            except AuthError:
                raise
            except ApiError as exc:
                lines.append(f"兑换失败：{exc}")

    return lines


# ==================== 5. 提现（最后执行） ====================

def withdraw_all(session, token, device_id):
    """所有任务执行完后统一提现：托管收益 + 钻石兑换现金"""
    lines = []
    if HOST_ENABLED and WITHDRAW_AMOUNT > 0:
        lines.append("托管收益：")
        lines.extend(withdraw_from(session, token, device_id, WITHDRAW_SOURCE, WITHDRAW_AMOUNT))
    if DIAMOND_ENABLED and DIAMOND_WITHDRAW_AMOUNT > 0:
        lines.append("钻石兑换现金：")
        lines.extend(
            withdraw_from(session, token, device_id, "commission", DIAMOND_WITHDRAW_AMOUNT)
        )
    return lines


# ==================== 3. 幸运转盘 ====================

def _state_key(account):
    return hashlib.sha256(str(account).encode("utf-8")).hexdigest()[:16]


def _load_state():
    try:
        with open(STATE_FILE, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save_state(state):
    try:
        tmp = STATE_FILE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(state, fh, ensure_ascii=False)
        os.replace(tmp, STATE_FILE)
    except OSError:
        pass


def load_used_projects(account):
    today = datetime.now().strftime("%Y-%m-%d")
    entry = _load_state().get(_state_key(account)) or {}
    if entry.get("date") != today:
        return set()
    return {str(x) for x in entry.get("used") or []}


def mark_used_project(account, project_id):
    today = datetime.now().strftime("%Y-%m-%d")
    state = _load_state()
    entry = state.get(_state_key(account)) or {}
    used = {str(x) for x in entry.get("used") or []} if entry.get("date") == today else set()
    used.add(str(project_id))
    state[_state_key(account)] = {"date": today, "used": sorted(used)}
    _save_state(state)


def get_lottery(session, token, device_id):
    return call(
        session,
        "GET",
        "/user/lottery?page=1&page_size=20",
        token=token,
        device_id=device_id,
    )


def list_projects(session, token, device_id):
    data = call(
        session,
        "GET",
        "/publications?type=project&page=1&page_size=20",
        token=token,
        device_id=device_id,
    )
    return data.get("list") or []


def browse_once(session, token, device_id, account, project):
    project_id = project.get("id")
    start = call(
        session,
        "POST",
        "/user/lottery/task/browse-start",
        token=token,
        payload={},
        device_id=device_id,
    )
    browse_token = str(start.get("token") or "")
    if not browse_token:
        raise ApiError("browse-start 未返回 token")
    wait_seconds = int(start.get("required_seconds") or 30)
    wait_seconds = max(1, int(wait_seconds * WAIT_SCALE))
    log(f"  浏览项目 {project_id}，等待 {wait_seconds} 秒")
    time.sleep(wait_seconds + random.uniform(2, 4))

    if UNLOCK_CONTACTS:
        try:
            call(
                session,
                "POST",
                f"/publications/{project_id}/unlock-contacts",
                token=token,
                payload={},
                device_id=device_id,
            )
        except AuthError:
            raise
        except ApiError as exc:
            log(f"  解锁联系方式失败（{exc}），继续记录互动")

    call(
        session,
        "POST",
        "/user/lottery/task/browse-interact",
        token=token,
        payload={"token": browse_token, "project_id": project_id},
        device_id=device_id,
    )
    result = call(
        session,
        "POST",
        "/user/lottery/task/browse-finish",
        token=token,
        payload={"token": browse_token},
        device_id=device_id,
    )
    mark_used_project(account, project_id)
    try:
        added = int(result.get("draws_added") or 1)
    except (TypeError, ValueError):
        added = 1
    return added, result.get("tasks") or {}


def run_browse_tasks(session, token, device_id, account, info):
    tasks = info.get("tasks") or {}
    if not tasks.get("browse_enabled"):
        return ["浏览任务未开启，跳过"]
    try:
        remain = int(tasks.get("browse_remain_today") or 0)
    except (TypeError, ValueError):
        remain = 0
    if remain <= 0:
        return ["今日浏览任务已达上限，跳过"]

    limit = remain if MAX_BROWSE <= 0 else min(remain, MAX_BROWSE)
    used = load_used_projects(account)
    projects = [p for p in list_projects(session, token, device_id) if str(p.get("id")) not in used]
    if not projects:
        return ["没有可用的新项目（同一项目每日限 1 次），跳过"]

    lines = []
    ok = 0
    failures = 0
    for _ in range(min(limit, len(projects))):
        if not projects:
            break
        project = projects.pop(0)
        try:
            added, new_tasks = browse_once(session, token, device_id, account, project)
            ok += 1
            lines.append(f"浏览项目 {project.get('id')} 完成，+{added} 次抽奖机会")
            if new_tasks:
                try:
                    remain = int(new_tasks.get("browse_remain_today") or 0)
                except (TypeError, ValueError):
                    pass
            if remain <= 0:
                break
        except AuthError:
            raise
        except ApiError as exc:
            failures += 1
            lines.append(f"浏览项目 {project.get('id')} 失败 - {exc}")
            if failures >= 3:
                break
    if ok == 0 and not lines:
        lines.append("浏览任务未完成")
    return lines


def draw_all(session, token, device_id, info):
    try:
        remaining = int(info.get("remaining") or 0)
    except (TypeError, ValueError):
        remaining = 0
    if remaining <= 0:
        return ["今日无抽奖次数，跳过"]
    limit = min(remaining, MAX_DRAW) if MAX_DRAW > 0 else 0
    if limit <= 0:
        return ["QM_LOTTERY_MAX_DRAW=0，跳过抽奖"]

    lines = []
    names = []
    for _ in range(limit):
        try:
            data = call(
                session,
                "POST",
                "/user/lottery/draw",
                token=token,
                payload={},
                device_id=device_id,
            )
        except AuthError:
            raise
        except ApiError as exc:
            lines.append(f"抽奖失败 - {exc}")
            break
        record = data.get("record") or {}
        name = (
            record.get("name")
            or record.get("reward_text")
            or record.get("prize_name")
            or record.get("type")
            or "奖励"
        )
        names.append(str(name))
        try:
            remaining = int(data.get("remaining") or 0)
        except (TypeError, ValueError):
            remaining = 0
        if remaining <= 0:
            break
        time.sleep(1)

    if names:
        summary = {}
        for n in names:
            summary[n] = summary.get(n, 0) + 1
        detail = "、".join(f"{k}×{v}" if v > 1 else k for k, v in summary.items())
        lines.append(f"抽奖 {len(names)} 次，获得：{detail}")
        lines.append(f"剩余次数：{remaining}")
    return lines


def lottery(session, token, device_id, account):
    lines = []
    info = get_lottery(session, token, device_id)
    if BROWSE_ENABLED:
        lines.extend(run_browse_tasks(session, token, device_id, account, info))
        info = get_lottery(session, token, device_id)
    if DRAW_ENABLED:
        lines.extend(draw_all(session, token, device_id, info))
    return lines


# ==================== 执行与调度 ====================

def _run_with_auth(session, account, password, device_id, state, func):
    try:
        return func(session, state["token"], device_id)
    except AuthError:
        if not password:
            raise
        state["token"] = login(session, account, password, device_id)
        log("  token 失效，已重新登录")
        return func(session, state["token"], device_id)


def run_account(index, item):
    account = item["account"]
    password = item["password"]
    token = item["token"]
    device_id = make_device_id(account)
    session = requests.Session()
    lines = [f"[{index}] {mask_account(account)}"]

    if token:
        lines.append("使用已配置 token")
    else:
        if not password:
            raise ApiError("未配置密码（QM_PASSWORD 或 QM_ACCOUNTS）")
        token = login(session, account, password, device_id)
        lines.append("登录成功")

    state = {"token": token}
    modules = []
    if CHECKIN_ENABLED:
        modules.append(("签到", checkin))
    if HOST_ENABLED:
        modules.append(("红果托管", hosting))
    if LOTTERY_ENABLED:
        modules.append(("幸运转盘", lambda s, t, d: lottery(s, t, d, account)))
    if DIAMOND_ENABLED:
        modules.append(("钻石兑换", diamond_cash))
    if (HOST_ENABLED and WITHDRAW_AMOUNT > 0) or (
        DIAMOND_ENABLED and DIAMOND_WITHDRAW_AMOUNT > 0
    ):
        modules.append(("提现（最后执行）", withdraw_all))

    failures = 0
    for label, func in modules:
        lines.append(f"{label}：")
        try:
            result = _run_with_auth(session, account, password, device_id, state, func)
            lines.extend(f"  {x}" for x in result)
        except (ApiError, requests.RequestException) as exc:
            failures += 1
            lines.append(f"  失败：{exc}")
            log(f"[{index}] {label} 失败：{exc}")

    for line in lines:
        log(line)
    return lines, failures


def load_accounts():
    accounts = []
    for line in re.split(r"[&\n]+", os.getenv("QM_ACCOUNTS", "")):
        line = line.strip()
        if not line:
            continue
        if "----" in line:
            account, password = line.split("----", 1)
        elif "#" in line:
            account, password = line.split("#", 1)
        else:
            account, password = line, ""
        account = account.strip()
        if account:
            accounts.append({"account": account, "password": password.strip(), "token": ""})

    if not accounts:
        account = os.getenv("QM_ACCOUNT", "").strip()
        if account:
            accounts.append(
                {"account": account, "password": os.getenv("QM_PASSWORD", ""), "token": ""}
            )

    token = os.getenv("QM_TOKEN", "").strip()
    if token and len(accounts) == 1:
        accounts[0]["token"] = token
    return accounts


def main():
    accounts = load_accounts()
    if not accounts:
        log("未配置账号：请在青龙环境变量中设置 QM_ACCOUNT + QM_PASSWORD，或 QM_ACCOUNTS（账号----密码）")
        return 1

    enabled = []
    if CHECKIN_ENABLED:
        enabled.append("签到")
    if HOST_ENABLED:
        enabled.append("红果托管")
    if LOTTERY_ENABLED:
        enabled.append("幸运转盘")
    if DIAMOND_ENABLED:
        enabled.append("钻石兑换")
    if (HOST_ENABLED and WITHDRAW_AMOUNT > 0) or (
        DIAMOND_ENABLED and DIAMOND_WITHDRAW_AMOUNT > 0
    ):
        enabled.append("提现（最后）")
    log(f"全民乐赚每日任务开始，共 {len(accounts)} 个账号；执行项：{'、'.join(enabled) or '无'}")
    if not enabled:
        log("所有任务开关均已关闭，仅验证登录")

    lines = []
    failed = 0
    for index, item in enumerate(accounts, 1):
        try:
            account_lines, account_failures = run_account(index, item)
            lines.extend(account_lines)
            failed += account_failures
        except (ApiError, requests.RequestException) as exc:
            failed += 1
            line = f"[{index}] {mask_account(item['account'])}：任务失败 - {exc}"
            log(line)
            lines.append(line)
        if index < len(accounts) and GAP:
            time.sleep(GAP + random.uniform(0, GAP * 0.3))

    content = "\n".join(lines)
    log("全部完成\n" + content)
    try:
        from notify import send

        send("全民乐赚每日任务", content)
    except Exception:
        pass
    return 1 if failed else 0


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