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
# 最后修改: 2026-12-16 21:01
"""
金币小店 · 青龙抢金币脚本（全自动 · 打码内置）

================================================
依赖：pip3 install pycryptodome requests
活动地址：应用商店搜索下载金币小店APP
必填:输入邀请码:HP2uAtEL

环境变量（只配一个）：
    GOLDSHOP        账号#密码，例如  18888888888#123456789
                    多个账号用换行或 & 分隔：
                        18888888888#pwd1&13711112222#pwd2

可选环境变量：
    GOLDSHOP_PUSH   pushplus token（推送通知）
    GOLDSHOP_API    API 域名，默认 https://coinapi.gcsgcs.com

打码服务账号已内置，无需配置。

用法：
    青龙定时任务  task goldshop/grabcoin.py

定时建议：0 10,14,18,22 * * *   （交易时段 09:30~23:50）
"""
import os
import sys
import json
import time
import re
import base64
import traceback

try:
    import requests
    from Crypto.PublicKey import RSA
    from Crypto.Cipher import PKCS1_v1_5
except ImportError:
    print('缺少依赖，请执行: pip3 install pycryptodome requests')
    sys.exit(1)

# 清理代理环境变量，避免走系统代理
for _k in list(os.environ):
    if _k.lower() in ('http_proxy', 'https_proxy', 'all_proxy', 'ftp_proxy'):
        os.environ.pop(_k, None)

# 优先用 curl_cffi 模拟浏览器 TLS 指纹（绕过阿里云 WAF 对 python-requests 指纹的拦截）
try:
    from curl_cffi import requests as _creq
    SESSION = _creq.Session(impersonate='chrome110')
    TLS_MODE = 'curl_cffi(chrome110指纹)'
except ImportError:
    SESSION = requests.Session()
    SESSION.trust_env = False
    TLS_MODE = 'requests(原生TLS，可能被WAF拦截，建议 pip3 install curl_cffi)'

# ============================================================
# 内置配置
# ============================================================
# 打码服务（后端硬编码，用户无需配置）
ANTICAP_URL = 'http://103.216.228.185:6688'
ANTICAP_USER = 'admin'
ANTICAP_PWD = 'admin'

API = os.getenv('GOLDSHOP_API', 'https://coinapi.gcsgcs.com').strip().rstrip('/')
ACCOUNTS_RAW = os.getenv('GOLDSHOP', '').strip()
PUSH = os.getenv('GOLDSHOP_PUSH', '').strip()

# 客户端公钥（公开信息，用于加密登录密码）
PUBLIC_PEM = """-----BEGIN PUBLIC KEY-----
MIIBIjANBgkqhkiG9w0BAQEFAAOCAQ8AMIIBCgKCAQEAzZmfknFqDMn21XfaMyCG
yNfn5smYPrlpM7i295QSMY2d0mEmzVFFYaaV5dRpNX9Qa/63iB+t+q/Ak1nPyj33
y15h03WyNBSkBFKl/jPvAG/tsOMgJfc2HX/xVdrtPbryaY/XP5DKCsAfm8zHm3SB
AgN38TKeF4jUmXXIkcMwUDToK79J1ry0WsC/6pEmrT6Di5niYZ24BH1lR6OLon4A
uFOQ/pMeu6Wx2QuJjBSN3kg1bJPFQopLVbeIGdzJ1CIk9SbMF4yz+iRbqUBIBwBL
5Yr94UJWP1zkjfu6WQgw23o1hiNNVSLD6yre6bEt33ANdOL624uQdhVK1jnjllYz
LQIDAQAB
-----END PUBLIC KEY-----"""

HEADERS = {
    'User-Agent': ('Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 '
                   '(KHTML, like Gecko) Chrome/144.0.0.0 Mobile Safari/537.36 Dart/3.9'),
    'Accept': 'application/json',
    'Accept-Language': 'zh-CN,zh;q=0.9',
    'Content-Type': 'application/json',
    'platform': 'android',
}


# ============================================================
# 工具
# ============================================================
def log(msg):
    """安全打印，兼容青龙/Windows 的 GBK 终端"""
    line = time.strftime('[%H:%M:%S] ') + str(msg)
    try:
        print(line, flush=True)
    except UnicodeEncodeError:
        enc = sys.stdout.encoding or 'utf-8'
        print(line.encode(enc, 'replace').decode(enc, 'replace'), flush=True)


def notify(title, content):
    if not PUSH:
        return
    try:
        requests.post('http://www.pushplus.plus/send',
                      json={'token': PUSH, 'title': title, 'content': content},
                      timeout=10)
    except Exception:
        pass


def rsa_encrypt(plain):
    key = RSA.import_key(PUBLIC_PEM)
    return base64.b64encode(PKCS1_v1_5.new(key).encrypt(plain.encode())).decode()


def parse_accounts(raw):
    """解析 账号#密码 列表，支持 & 或换行分隔"""
    out = []
    if not raw:
        return out
    for seg in raw.replace('\n', '&').replace(';', '&').split('&'):
        seg = seg.strip()
        if not seg:
            continue
        if '#' not in seg:
            log('跳过格式错误的账号项（应为 账号#密码）: %s' % seg[:20])
            continue
        u, p = seg.split('#', 1)
        u, p = u.strip(), p.strip()
        if u and p:
            out.append((u, p))
    return out


# ============================================================
# 打码服务（自动登录 + token 缓存）
# ============================================================
class Ocr:
    def __init__(self):
        self.token = None
        self.cache_file = os.path.expanduser('~/.anticap_token.json')

    def _load_cache(self):
        try:
            with open(self.cache_file) as f:
                d = json.load(f)
            if d.get('exp', 0) > time.time() + 300:
                return d.get('token')
        except Exception:
            pass
        return None

    def _save_cache(self, token):
        # AntiCAP JWT 有效期约 60 天，取 55 天保守
        try:
            with open(self.cache_file, 'w') as f:
                json.dump({'token': token, 'exp': time.time() + 55 * 86400}, f)
        except Exception:
            pass

    def login(self):
        tok = self._load_cache()
        if tok:
            self.token = tok
            return True
        try:
            r = requests.post(ANTICAP_URL + '/api/login',
                              data={'username': ANTICAP_USER,
                                    'password': ANTICAP_PWD,
                                    'grant_type': 'password'},
                              timeout=20)
            j = r.json()
            tok = j.get('access_token')
            if tok:
                self.token = tok
                self._save_cache(tok)
                log('打码服务登录成功（余额 %s）' % j.get('balance'))
                return True
            log('打码服务登录失败: %s' % json.dumps(j, ensure_ascii=False)[:150])
        except Exception as e:
            log('打码服务连接失败: %s' % str(e)[:150])
        return False

    def recognize(self, img_base64):
        """识别验证码，失败返回 None"""
        if not self.token and not self.login():
            return None
        for _ in range(2):   # token 可能失效，重登一次
            try:
                r = requests.post(ANTICAP_URL + '/api/ocr',
                                  json={'img_base64': img_base64},
                                  headers={'Authorization': 'Bearer ' + self.token,
                                           'Content-Type': 'application/json'},
                                  timeout=60)
                if r.status_code == 401:
                    self.token = None
                    if not self.login():
                        return None
                    continue
                j = r.json()
                res = j.get('result')
                if res:
                    return str(res).strip()
                log('打码返回无 result: %s' % json.dumps(j, ensure_ascii=False)[:150])
                return None
            except Exception as e:
                log('打码请求异常: %s' % str(e)[:120])
                return None
        return None


OCR = Ocr()


# ============================================================
# 金币小店 API
# ============================================================
def waf_solve(html):
    """识别阿里云 WAF JS 挑战页并计算 acw_sc__v2 cookie，成功返回 True"""
    m = re.search(r"arg1\s*=\s*'([0-9A-Fa-f]{40})'", html)
    if not m:
        return False
    # 公开的 acw_sc__v2 算法：重排 + 与固定掩码异或
    pos = [15, 35, 29, 24, 33, 16, 1, 38, 10, 9, 19, 31, 40, 27, 22,
           23, 25, 13, 6, 11, 39, 18, 20, 8, 14, 21, 32, 26, 2, 30,
           7, 4, 17, 5, 3, 28, 34, 37, 12, 36]
    mask = '3000176000856006061501533003690027800375'
    arg1 = m.group(1)
    s = ['0'] * 40
    for i in range(40):
        s[pos[i] - 1] = arg1[i]
    v = ''
    for i in range(0, 40, 2):
        v += format(int(s[i] + s[i + 1], 16) ^ int(mask[i:i + 2], 16), '02x')
    SESSION.cookies.set('acw_sc__v2', v)
    return True


def dns_diag():
    """启动时打印 API 域名解析 IP，便于发现 DNS 劫持"""
    try:
        import socket
        ip = socket.gethostbyname('coinapi.gcsgcs.com')
        log('API 解析 IP: %s' % ip)
    except Exception:
        pass


def api(path, method='GET', params=None, body=None, token=None, timeout=25):
    url = API + path
    h = dict(HEADERS)
    if token:
        h['Authorization'] = 'Bearer ' + token
    for attempt in (1, 2):   # 第2次：WAF cookie 算出后重试
        try:
            if method == 'GET':
                r = SESSION.get(url, params=params, headers=h, timeout=timeout)
            else:
                r = SESSION.post(url, params=params,
                                 json=(body if body is not None else {}),
                                 headers=h, timeout=timeout)
            try:
                return r.json()
            except Exception:
                txt = r.text or ''
                if attempt == 1 and waf_solve(txt):
                    log('  WAF 挑战页已自动通过，重试 %s' % path)
                    continue
                if attempt == 1:
                    log('  非JSON响应（%s）: %s' % (r.status_code, txt[:400]))
                return {'_raw': txt[:250], '_status': r.status_code}
        except Exception as e:
            return {'_err': str(e)[:180]}
    return {'_err': 'retry exhausted'}


def token_cache_file(user):
    return os.path.expanduser('~/.goldshop_token_%s.json' % user)


def load_token(user):
    try:
        with open(token_cache_file(user)) as f:
            d = json.load(f)
        if d.get('exp', 0) > time.time() + 600:
            return d.get('token')
    except Exception:
        pass
    return None


def save_token(user, token, expires_in=604800):
    try:
        with open(token_cache_file(user), 'w') as f:
            json.dump({'token': token, 'exp': time.time() + int(expires_in)}, f)
    except Exception:
        pass


def drop_token(user):
    try:
        os.remove(token_cache_file(user))
    except Exception:
        pass


def login(user, pwd):
    cached = load_token(user)
    if cached:
        chk = api('/Api/User/GetUserInfo', 'POST', body={}, token=cached)
        if chk.get('status') and chk.get('data'):
            log('  复用缓存 token')
            return cached
        drop_token(user)

    for attempt in range(1, 4):
        r = api('/api/User/GetPwdLoginCode', 'GET', params={'mobile': user})
        d = r.get('data') or {}
        ck, b64 = d.get('cachkey'), d.get('base64str', '')
        if not ck:
            log('  第%d次取码失败: %s' % (attempt, json.dumps(r, ensure_ascii=False)[:150]))
            time.sleep(2)
            continue

        code = OCR.recognize(b64)
        if not code:
            log('  第%d次打码失败' % attempt)
            time.sleep(1)
            continue

        rr = api('/Api/User/GetLoginByUserName', 'POST',
                 body={'userName': user, 'password': rsa_encrypt(pwd),
                       'code': code, 'cachkey': ck})
        if rr.get('status') and (rr.get('data') or {}).get('token'):
            dd = rr['data']
            save_token(user, dd['token'], dd.get('expires_in', 604800))
            log('  登录成功（验证码 %s，第%d次）' % (code, attempt))
            return dd['token']

        log('  第%d次登录失败（验证码 %s）: %s' % (attempt, code, rr.get('msg')))
        time.sleep(2)

    log('  登录失败，已达最大重试')
    return None


# ============================================================
# 业务动作
# ============================================================
def claim_pending(token):
    got, w_sum = 0, 0.0
    r = api('/api/grabcoin/pending/list', 'GET', token=token)
    lst = (r.get('data') or {}).get('list') or []
    log('  待领取 %d 条' % len(lst))
    for item in lst:
        pno = item.get('pendingNo')
        rr = api('/api/grabcoin/pending/claim', 'POST',
                 body={'pendingNo': pno}, token=token)
        if rr.get('status'):
            dd = rr.get('data') or {}
            w = float(dd.get('claimedWeight') or item.get('weight') or 0)
            got += 1
            w_sum += w
            log('    领取 %s → %sg' % (pno, w))
        else:
            log('    领取失败 %s: %s' % (pno, rr.get('msg')))
        time.sleep(1.5)
    return got, w_sum


def grab_bubbles(token, max_round=3):
    """气泡可能分批放出，多轮尝试"""
    got, w_sum = 0, 0.0
    for rnd in range(1, max_round + 1):
        r = api('/api/grabcoin/chances/bubbles', 'GET', token=token)
        d = r.get('data') or {}
        bubbles = d.get('bubbles') or []
        log('  第%d轮：气泡 %d 个（今日 %s/%s）' %
            (rnd, len(bubbles), d.get('todayGrabbed'), d.get('todayTotal')))

        if not bubbles:
            if rnd < max_round:
                time.sleep(5)
            continue

        for b in bubbles:
            cno = b.get('chanceNo') or b.get('no') or b.get('id')
            if not cno:
                continue
            rr = api('/api/grabcoin/chances/grab', 'POST',
                     body={'chanceNo': cno}, token=token)
            if rr.get('status'):
                dd = rr.get('data') or {}
                w = float(dd.get('weight') or 0)
                got += 1
                w_sum += w
                log('    抢到 %s → %sg' % (cno, w))
            else:
                log('    抢失败 %s: %s' % (cno, rr.get('msg')))
            time.sleep(1.8)

        if rnd < max_round:
            time.sleep(3)
    return got, w_sum


def summary(token):
    a = (api('/api/grabcoin/equity/account', 'GET', token=token).get('data') or {})
    g = (api('/api/Gold/GetUserGoldWeight', 'GET', token=token).get('data') or {})
    return ('权益 %sg（累计 %sg / 上限 %sg）｜黄金 %sg' % (
        a.get('totalWeight', 0), a.get('totalEarnedWeight', 0),
        a.get('maxCapacityWeight', 0), g.get('totalWeight', 0)))


# ============================================================
# 单账号处理
# ============================================================
def run_account(idx, user, pwd):
    log('-' * 52)
    log('账号 %d/%d：%s' % (idx, len(ACCOUNTS), user))
    log('-' * 52)

    token = login(user, pwd)
    if not token:
        return {'user': user, 'ok': False, 'err': '登录失败',
                'claim': 0, 'claim_w': 0, 'grab': 0, 'grab_w': 0, 'sum': ''}

    info = api('/Api/User/GetUserInfo', 'POST', body={}, token=token).get('data') or {}
    log('  昵称 %s（grade=%s）' % (info.get('nickName'), info.get('grade')))

    n1 = w1 = n2 = w2 = 0
    try:
        n1, w1 = claim_pending(token)
    except Exception:
        log('  领权益异常: ' + traceback.format_exc()[:200])

    try:
        n2, w2 = grab_bubbles(token)
    except Exception:
        log('  抢金币异常: ' + traceback.format_exc()[:200])

    try:
        s = summary(token)
    except Exception:
        s = ''

    log('  小结：领 %d 条(%sg) / 抢 %d 个(%sg)' %
        (n1, round(w1, 4), n2, round(w2, 4)))
    if s:
        log('  ' + s)

    return {'user': user, 'ok': True, 'err': '',
            'claim': n1, 'claim_w': w1,
            'grab': n2, 'grab_w': w2, 'sum': s}


# ============================================================
# 主流程
# ============================================================
ACCOUNTS = []


def main():
    global ACCOUNTS
    log('=' * 52)
    log('金币小店 · 抢金币任务启动')
    log('=' * 52)

    ACCOUNTS = parse_accounts(ACCOUNTS_RAW)
    if not ACCOUNTS:
        log('环境变量 GOLDSHOP 未配置或格式错误')
        log('正确格式：账号#密码      例：19114999942#qwe147258')
        log('多账号：  账号1#密码1&账号2#密码2')
        return 1

    dns_diag()
    log('HTTP 引擎: %s' % TLS_MODE)

    log('共 %d 个账号' % len(ACCOUNTS))

    if not OCR.login():
        log('打码服务不可用，任务终止')
        notify('金币小店 · 打码服务异常', '无法连接 AntiCAP')
        return 1

    results = []
    for i, (u, p) in enumerate(ACCOUNTS, 1):
        try:
            results.append(run_account(i, u, p))
        except Exception:
            log('账号 %s 处理异常:\n%s' % (u, traceback.format_exc()[:400]))
            results.append({'user': u, 'ok': False, 'err': '异常',
                            'claim': 0, 'claim_w': 0, 'grab': 0, 'grab_w': 0, 'sum': ''})
        if i < len(ACCOUNTS):
            time.sleep(3)

    # 汇总
    log('=' * 52)
    log('全部完成')
    log('=' * 52)
    lines = []
    tot_w = 0.0
    for r in results:
        if r['ok']:
            tot_w += r['claim_w'] + r['grab_w']
            lines.append('%s：领 %d 条(%sg) 抢 %d 个(%sg)\n  %s' % (
                r['user'], r['claim'], round(r['claim_w'], 4),
                r['grab'], round(r['grab_w'], 4), r['sum']))
        else:
            lines.append('%s：❌ %s' % (r['user'], r['err']))
    body = '\n'.join(lines)
    log(body)
    notify('金币小店 · 完成 共 +%sg' % round(tot_w, 4), body)
    return 0


if __name__ == '__main__':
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