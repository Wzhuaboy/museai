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
注册链接：https://aiyunkong.top/?ref=DD7HC9
AI 云控（aiyunkong.top）每日签到 - 青龙面板脚本

环境变量（任选其一，推荐第一个）：
  AIYUNKONG=手机号1#密码1&手机号2#密码2
  AIYUNKONG_ACCOUNTS=手机号1#密码1&手机号2#密码2

可选环境变量：
  AIYUNKONG_TIMEOUT=20       单次请求超时秒数
  AIYUNKONG_RETRIES=3        网络异常 / 5xx 时的最大尝试次数
  AIYUNKONG_BASE_URL=https://aiyunkong.top

依赖：
  pip3 install requests

抓包与 APK 结论：
  APK 是 WebView 壳，加载 https://aiyunkong.top/app
  登录：POST /api/auth/login，JSON {"phone":"...","password":"..."}，成功后下发 sid Cookie
  状态：GET  /api/home，字段 checkinDone
  签到：POST /api/checkin，空请求体，携带 sid Cookie
  成功：{"ok":true,"reward":5000}

青龙定时建议：
  10 8 * * *（面板时区 Asia/Shanghai）
"""

import os
import re
import sys
import time

try:
    import requests
except ImportError:
    print("[错误] 缺少 requests，请先执行：pip3 install requests", flush=True)
    raise SystemExit(1)


ACCOUNT_ENV_KEYS = ("AIYUNKONG", "AIYUNKONG_ACCOUNTS", "AIYUNKONG_ACCOUNT")
DEFAULT_BASE_URL = "https://aiyunkong.top"
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/159.0.0.0 Safari/537.36 Edg/159.0.0.0"
)
DUPLICATE_HINTS = ("已签到", "已签", "已经签到", "签过", "重复签到", "already")


class ApiError(Exception):
    """接口或业务异常。"""


def log(message):
    print("[{}] {}".format(time.strftime("%Y-%m-%d %H:%M:%S"), message), flush=True)


def mask_phone(phone):
    phone = str(phone or "")
    if len(phone) >= 7:
        return phone[:3] + "****" + phone[-4:]
    if len(phone) >= 3:
        return phone[:1] + "***" + phone[-1:]
    return "***"


def parse_accounts(raw_value):
    """解析 手机号#密码&手机号#密码，返回 (accounts, errors, warnings)。"""
    normalized = (
        str(raw_value or "")
        .replace("＃", "#")
        .replace("＆", "&")
        .replace("\r\n", "\n")
        .replace("\r", "\n")
    )
    chunks = re.split(r"[&\n]+", normalized)

    accounts = []
    errors = []
    warnings = []
    seen_phones = set()

    for index, chunk in enumerate(chunks, 1):
        item = chunk.strip()
        if not item:
            continue

        if "#" not in item:
            errors.append("第{}项格式有误：缺少 # 分隔符".format(index))
            continue

        phone, password = item.split("#", 1)
        phone = re.sub(r"\s+", "", phone)
        password = password.strip()

        if not re.fullmatch(r"1\d{10}", phone):
            errors.append("第{}项手机号格式有误：{}".format(index, mask_phone(phone)))
            continue
        if not password:
            errors.append("第{}项密码为空（{}）".format(index, mask_phone(phone)))
            continue
        if phone in seen_phones:
            warnings.append("第{}项手机号 {} 重复，已跳过".format(index, mask_phone(phone)))
            continue

        seen_phones.add(phone)
        accounts.append((phone, password))

    return accounts, errors, warnings


def load_raw_accounts():
    for key in ACCOUNT_ENV_KEYS:
        value = os.getenv(key, "")
        if value and value.strip():
            return value, key
    return "", ""


def decode_response(response):
    try:
        data = response.json()
    except ValueError:
        text = (response.text or "").strip().replace("\n", " ")
        return {
            "ok": False,
            "error": "非 JSON 响应（HTTP {}）：{}".format(response.status_code, text[:160]),
        }

    if not isinstance(data, dict):
        return {"ok": False, "error": "响应格式异常：{}".format(str(data)[:160])}
    return data


def is_duplicate_message(message):
    text = str(message or "").lower()
    return any(hint in text for hint in DUPLICATE_HINTS)


class AiyunkongClient(object):
    def __init__(self, base_url, timeout, retries):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.retries = max(1, int(retries))
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": USER_AGENT,
                "Accept": "application/json, text/plain, */*",
                "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
                "Content-Type": "application/json",
                "Origin": self.base_url,
                "Referer": self.base_url + "/app",
            }
        )

    def close(self):
        try:
            self.session.close()
        except Exception:
            pass

    def _request(self, method, path, **kwargs):
        url = self.base_url + path
        last_error = None

        for attempt in range(1, self.retries + 1):
            try:
                response = self.session.request(
                    method, url, timeout=self.timeout, **kwargs
                )
            except requests.RequestException as exc:
                last_error = exc
                if attempt < self.retries:
                    time.sleep(min(2 ** (attempt - 1), 4))
                    continue
                raise ApiError("网络请求失败：{}".format(exc))

            if response.status_code >= 500 and attempt < self.retries:
                time.sleep(min(2 ** (attempt - 1), 4))
                continue
            return response

        raise ApiError("网络请求失败：{}".format(last_error or "未知错误"))

    def login(self, phone, password):
        response = self._request(
            "POST",
            "/api/auth/login",
            json={"phone": phone, "password": password},
        )
        data = decode_response(response)

        if 200 <= response.status_code < 300 and data.get("ok"):
            if not self.session.cookies.get("sid"):
                raise ApiError("登录响应成功，但未收到 sid Cookie")
            return data

        error = data.get("error") or data.get("msg") or "HTTP {}".format(response.status_code)
        raise ApiError("登录失败：{}".format(error))

    def get_home(self):
        response = self._request("GET", "/api/home")
        data = decode_response(response)

        if 200 <= response.status_code < 300 and data.get("ok"):
            return data

        error = data.get("error") or data.get("msg") or "HTTP {}".format(response.status_code)
        raise ApiError("读取签到状态失败：{}".format(error))

    def checkin(self):
        # 抓包中 Content-Length: 0 且 Content-Type: application/json
        response = self._request("POST", "/api/checkin", data=b"")
        return response.status_code, decode_response(response)


def run_account(client, phone, password):
    """执行单个账号流程，返回 success / already；失败时抛出 ApiError。"""
    display = mask_phone(phone)

    client.login(phone, password)
    log("{} 登录成功".format(display))

    done = False
    try:
        home = client.get_home()
        done = bool(home.get("checkinDone"))
        month_count = home.get("checkinMonthCount")
    except ApiError as exc:
        month_count = None
        log("{} 读取签到状态失败，继续尝试直接签到：{}".format(display, exc))

    if done:
        extra = ""
        if isinstance(month_count, int):
            extra = "（本月已签 {} 天）".format(month_count)
        log("{} 今日已签到，跳过{}".format(display, extra))
        return "already"

    status, data = client.checkin()
    message = data.get("error") or data.get("msg") or "HTTP {}".format(status)

    if 200 <= status < 300 and data.get("ok"):
        reward = data.get("reward")
        if reward is None:
            log("{} 签到成功".format(display))
        else:
            log("{} 签到成功，获得 {} Token".format(display, reward))
        return "success"

    if is_duplicate_message(message):
        log("{} 今日已签到（{}），按成功处理".format(display, message))
        return "already"

    raise ApiError("签到失败：{}".format(message))


def main():
    base_url = os.getenv("AIYUNKONG_BASE_URL", DEFAULT_BASE_URL).strip() or DEFAULT_BASE_URL
    try:
        timeout = float(os.getenv("AIYUNKONG_TIMEOUT", "20"))
    except ValueError:
        timeout = 20.0
    try:
        retries = int(os.getenv("AIYUNKONG_RETRIES", "3"))
    except ValueError:
        retries = 3

    raw_accounts, env_key = load_raw_accounts()
    if not raw_accounts:
        log(
            "缺少环境变量 AIYUNKONG，示例：AIYUNKONG=手机号1#密码1&手机号2#密码2"
        )
        return 1

    accounts, errors, warnings = parse_accounts(raw_accounts)
    log("读取环境变量 {}，解析到 {} 个账号".format(env_key, len(accounts)))

    for warning in warnings:
        log("[提示] {}".format(warning))
    for error in errors:
        log("[格式错误] {}".format(error))

    if not accounts:
        log("没有可执行的账号")
        return 1

    summary = {"success": 0, "already": 0, "failed": 0}

    for index, (phone, password) in enumerate(accounts, 1):
        display = mask_phone(phone)
        log("===== 账号 {}/{} {} =====".format(index, len(accounts), display))

        client = AiyunkongClient(base_url, timeout, retries)
        try:
            outcome = run_account(client, phone, password)
            summary[outcome] += 1
        except ApiError as exc:
            log("{} 处理失败：{}".format(display, exc))
            summary["failed"] += 1
        except Exception as exc:  # 单个账号异常不影响后续账号
            log("{} 未知异常：{}: {}".format(display, type(exc).__name__, exc))
            summary["failed"] += 1
        finally:
            client.close()

        if index < len(accounts):
            time.sleep(0.8)

    total = len(accounts)
    log(
        "签到汇总：总计={total} 成功={success} 已签到={already} 失败={failed}".format(
            total=total,
            success=summary["success"],
            already=summary["already"],
            failed=summary["failed"],
        )
    )

    return 0 if summary["failed"] == 0 else 1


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