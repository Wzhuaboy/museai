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
 养鱼大亨 (https://yangyudh.top/) 每日签到  ——  青龙面板脚本
 依赖：requests（青龙镜像自带，无需额外安装）

 签到规则（站点页面文案）：
   每天签到领取 1 元现金奖励；连续签到满 15 天额外领取 66 元全勤奖励。

 接口（取自前端 JS 包 api-*.js / checkin-*.js，已实测）：
   POST /api/login         参数 phone / password        -> {status:1, token, user}
   GET  /api/clock         请求头 token                 -> {status:1, has_signed, clock_count, bonus_total}
   POST /api/clock_today   请求头 token                 -> {status:1, msg}
   鉴权方式：token 放在 HTTP 请求头 token 中（前端存于 localStorage）

 环境变量（三种填法任选，可混用，多账号用 & 或换行分隔）：
   YYDH         推荐。格式：手机号----密码   或   直接填 token
                例：13800001111----abc123&eyJhbGciOi...
   YYDH_TOKEN   只填 token（单账号省事）
   YYDH_PHONE + YYDH_PASSWORD   只填手机号和密码（单账号省事）
   —— 也可以直接改下面的 YYDH_ACCOUNTS_RAW，环境变量优先 ——

   选填：
   YYDH_TIMEOUT   单次请求超时秒数，默认 25
   YYDH_RETRY     接口失败重试次数，默认 3
   YYDH_GAP       多账号之间的间隔秒数（自动 ±30% 抖动），默认 6

 青龙定时建议：0 9 * * *   （每天 09:00，可自行改成喜欢的时段）
======================================================================
"""

import os
import re
import sys
import time
import random

try:
    import requests
except ImportError:
    print("[!] 缺少 requests 依赖，请在青龙面板「依赖管理 → Python依赖」里安装 requests")
    sys.exit(1)

# ======================================================================
#  ★ 不想配环境变量时，把账号写在这里：'手机号----密码&手机号----密码'
#    或直接写 token：'xxxxxtokenxxxxx'
# ======================================================================
YYDH_ACCOUNTS_RAW = ''
# ======================================================================

HOST = "https://yangyudh.top"
UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
      "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
SEP = "----"


def env(name, default=""):
    v = os.environ.get(name)
    return v.strip() if v and v.strip() else default


TIMEOUT = int(env("YYDH_TIMEOUT", "25") or 25)
RETRY = max(1, int(env("YYDH_RETRY", "3") or 3))
GAP = float(env("YYDH_GAP", "6") or 6)


# ----------------------------------------------------------------------
# 账号解析
# ----------------------------------------------------------------------
def mask(value):
    """日志里不暴露完整凭据"""
    value = value or ""
    if re.fullmatch(r"1[3-9]\d{9}", value):
        return value[:3] + "****" + value[-4:]
    if len(value) <= 10:
        return value[:2] + "***"
    return value[:6] + "…" + value[-4:]


def load_accounts():
    """返回 [{'kind': 'password'|'token', 'phone':.., 'password':.., 'token':.., 'label':..}]"""
    raw_items = []

    for src in (env("YYDH"), env("YYDH_ACCOUNTS"), YYDH_ACCOUNTS_RAW):
        for part in re.split(r"[&\n;；]+", src or ""):
            part = part.strip()
            if part:
                raw_items.append(part)

    phone, password = env("YYDH_PHONE"), env("YYDH_PASSWORD")
    if phone and password:
        raw_items.append(SEP.join([phone, password]))

    token_only = env("YYDH_TOKEN")
    if token_only:
        raw_items.extend(t.strip() for t in re.split(r"[&\n;；]+", token_only) if t.strip())

    accounts, seen = [], set()
    for item in raw_items:
        if SEP in item:
            p, w = item.split(SEP, 1)
            p, w = p.strip(), w.strip()
            if not (p and w):
                continue
            key = "pwd:" + p
            if key in seen:
                continue
            seen.add(key)
            accounts.append({"kind": "password", "phone": p, "password": w,
                             "token": "", "label": mask(p)})
        else:
            if item in seen:
                continue
            seen.add(item)
            accounts.append({"kind": "token", "phone": "", "password": "",
                             "token": item, "label": "token:" + mask(item)})

    if env("YYDH_PHONE") and not env("YYDH_PASSWORD"):
        print("[!] 检测到 YYDH_PHONE 但没有 YYDH_PASSWORD，已忽略该组合")
    return accounts


# ----------------------------------------------------------------------
# 站点客户端
# ----------------------------------------------------------------------
class Client(object):
    def __init__(self, token=""):
        self.s = requests.Session()
        self.token = token or ""
        self.s.headers.update({
            "User-Agent": UA,
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Origin": HOST,
            "Referer": HOST + "/user/checkin",
            "Content-Type": "application/x-www-form-urlencoded",
        })
        if self.token:
            self.s.headers["token"] = self.token

    def _call(self, method, path, data=None, need_token=True):
        """返回 (json_dict, error_text)。非 JSON（Cloudflare 拦截/维护页）时自动重试"""
        url = HOST + path
        last = "未知错误"
        for attempt in range(1, RETRY + 1):
            try:
                r = self.s.request(method, url, data=data, timeout=TIMEOUT, allow_redirects=False)
                ctype = (r.headers.get("Content-Type") or "").lower()
                try:
                    body = r.json()
                except ValueError:
                    body = None

                if isinstance(body, dict):
                    # 站点始终返回 {status:0/1, msg:...}
                    return body, None

                if r.status_code in (403, 429, 503):
                    last = "HTTP %d（疑似 Cloudflare 防护/限流）" % r.status_code
                elif "html" in ctype:
                    last = "返回的不是 JSON（可能是人机验证页），HTTP %d" % r.status_code
                else:
                    last = "响应格式异常，HTTP %d，前 120 字符：%s" % (r.status_code, r.text[:120].replace("\n", " "))
            except requests.exceptions.RequestException as e:
                last = "网络异常：%s" % (e.__class__.__name__ + " " + str(e))[:160]

            if attempt < RETRY:
                time.sleep(attempt * 2 + random.uniform(0.5, 2.0))
        return None, last

    def login(self, phone, password):
        body, err = self._call("POST", "/api/login",
                               {"phone": phone, "password": password}, need_token=False)
        if err:
            return False, err
        if body.get("status") != 1:
            return False, "登录失败：%s" % (body.get("msg") or "账号或密码错误")
        token = body.get("token") or (body.get("data") or {}).get("token") if isinstance(body.get("data"), dict) else body.get("token")
        if not token:
            return False, "登录成功但未返回 token 字段"
        self.token = token
        self.s.headers["token"] = token
        return True, "登录成功"

    def clock_info(self):
        return self._call("GET", "/api/clock")

    def clock_today(self):
        return self._call("POST", "/api/clock_today", {})


def is_need_login(body):
    """token 失效判断"""
    if not isinstance(body, dict):
        return False
    url = str(body.get("url") or "")
    msg = str(body.get("msg") or "")
    return body.get("status") == 0 and ("/login" in url or "登录" in msg)


# ----------------------------------------------------------------------
# 单账号执行
# ----------------------------------------------------------------------
def run_account(acc):
    """返回 (成功?, 结果短语)"""
    label = acc["label"]
    print("\n" + "-" * 54)
    print("[%s] 开始处理" % label)

    cli = Client(acc["token"])
    if acc["kind"] == "password":
        ok, msg = cli.login(acc["phone"], acc["password"])
        print("[%s] %s" % (label, msg))
        if not ok:
            return False, "登录失败"

    def fetch_info():
        """取签到状态，token 失效时（密码模式）自动重登一次"""
        body, err = cli.clock_info()
        if err:
            return None, err
        if is_need_login(body):
            if acc["kind"] == "password":
                ok, msg = cli.login(acc["phone"], acc["password"])
                if not ok:
                    return None, "token 失效且重新登录失败：%s" % msg
                body, err = cli.clock_info()
                if err:
                    return None, err
            else:
                return None, "token 已失效，请重新获取（浏览器 F12 → Application → Local Storage → token）"
        if body.get("status") != 1:
            return None, "读取签到状态失败：%s" % (body.get("msg") or "接口返回 status!=1")
        return body, None

    info, err = fetch_info()
    if info is None:
        print("[%s] %s" % (label, err))
        return False, "状态读取失败"

    signed = int(info.get("has_signed") or 0) == 1
    days = int(info.get("clock_count") or 0)
    bonus = info.get("bonus_total", info.get("total_bonus", info.get("bonus", 0)))
    print("[%s] 当前连签 %d 天，累计奖励 ¥%s，今日%s" % (label, days, bonus, "已签到" if signed else "未签到"))

    if signed:
        return True, "今日已签到（连签 %d 天）" % days

    body, err = cli.clock_today()
    if err:
        print("[%s] 提交签到失败：%s" % (label, err))
        return False, "签到请求失败"

    if is_need_login(body):
        print("[%s] 提交签到被拒绝：token 失效" % label)
        return False, "token 失效"

    if body.get("status") != 1:
        msg = body.get("msg") or "接口返回 status!=1"
        # 已经被别人（App/浏览器）签过了，属于正常情况
        if "已" in msg and ("签" in msg or "领" in msg):
            return True, "站点提示今日已签到：%s" % msg
        print("[%s] 签到未成功：%s" % (label, msg))
        return False, "签到失败"

    new_days = days + 1
    print("[%s] ✅ %s（连签 %d 天）" % (label, body.get("msg") or "签到成功 +1 元", new_days))
    return True, "签到成功 +1 元（连签 %d 天）" % new_days


# ----------------------------------------------------------------------
def main():
    print("=" * 54)
    print("养鱼大亨 每日签到  %s" % time.strftime("%Y-%m-%d %H:%M:%S"))
    print("=" * 54)

    accounts = load_accounts()
    if not accounts:
        print("[!] 未配置账号。请在青龙「环境变量」里新增 YYDH，")
        print("    值为 手机号----密码 或 站点 token，多账号用 & 或换行分隔。")
        print("    （也可以直接编辑本脚本顶部的 YYDH_ACCOUNTS_RAW）")
        return 2

    print("共 %d 个账号待处理" % len(accounts))

    ok_cnt, fail_cnt, results = 0, 0, []
    for idx, acc in enumerate(accounts):
        try:
            ok, short = run_account(acc)
        except Exception as e:                      # 兜底，单账号异常不影响其它账号
            ok, short = False, "脚本异常：%s" % e
            import traceback
            traceback.print_exc()
        results.append("%s：%s" % (acc["label"], short))
        ok_cnt += 1 if ok else 0
        fail_cnt += 0 if ok else 1
        if idx < len(accounts) - 1:
            wait = max(1.0, GAP * random.uniform(0.7, 1.3))
            print("\n[*] 间隔 %.1f 秒后继续下一个账号" % wait)
            time.sleep(wait)

    print("\n" + "=" * 54)
    print("执行汇总：成功 %d，失败 %d" % (ok_cnt, fail_cnt))
    for line in results:
        print("  - " + line)
    print("=" * 54)

    # 有失败时用非 0 退出，方便青龙「任务失败通知」抓出来
    return 0 if fail_cnt == 0 else 1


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