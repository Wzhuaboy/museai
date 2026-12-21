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
酷赚畅听 青龙脚本

注册链接：https://cds.shshuo.cn/kzct/index.html?invite=QA6KB9
邀请码：QA6KB9

环境变量（只配一个）：
    KZCT        账号#密码，例如  12345678911#qqq111
                多个账号用换行或 & 分隔：
                KZCT=13800000000#pwd1&13900000000#pwd2

可选环境变量：
    KZCT_DO_LISTEN   是否开启听歌任务，默认 1
    KZCT_DO_VIDEO    是否做看视频任务，默认 1
    KZCT_VIDEO_WAIT  看视频任务每次间隔秒数，默认 30
    KZCT_VIDEO_LIMIT 看视频任务单次最多做几个，默认 30
"""
import hashlib, hmac, json, os, sys, time, uuid, requests

ENDPOINT = "https://env-00jy738nefks.api-hz.cloudbasefunction.cn"
SPACE_ID = "env-00jy738nefks"
APP_ID = "2021006157699302"
ACCESS_KEY = "sI02V3A7vjmYvYuI"
SECRET_KEY = "5J7kM1OpX4mhaRQt"
SIGNED_KEYS = ["x-client-timestamp", "x-from-app-id", "x-from-env-id",
               "x-from-function-name", "x-from-instance-id", "x-to-env-id",
               "x-to-function-name"]

# TurboAd 激励视频上报（抓包还原，2026-12-19）
TURBO_BASE = "https://callback.turbo.top"
TURBO_APPID = "87777"
TURBO_SECRET = "898b00d0a6d876705af1d1b49f756736"
TURBO_PID = "48777701"
TURBO_DEVICE = "7b49dbc1-b6f8-4f3a-97f9-1993d260165e"
TURBO_NETWORK_ID = 28
TURBO_CP_PID = "28777701"     # 插屏广告位
TURBO_TASK_DATA = "%7B%22task_id%22%3A1%7D"   # URL 编码的 {"task_id":1}
S = requests.Session()
S.verify = False
try:
    import urllib3; urllib3.disable_warnings()
except Exception:
    pass


def _sha256(s):
    return hashlib.sha256(s.encode()).hexdigest()


def client_info():
    return {"PLATFORM": "web", "OS": "windows", "APPID": "__UNI__513C123",
            "DEVICEID": "17976162852992331204", "scene": 1001,
            "deviceModel": "PC", "deviceId": "17976162852992331204",
            "deviceType": "pc", "osName": "windows", "osVersion": "10 x64",
            "appId": "__UNI__513C123", "appName": "酷赚畅听",
            "appVersion": "1.0.0", "appVersionCode": "100",
            "appLanguage": "zh-Hans", "hostName": "chrome",
            "hostVersion": "159.0.0.0", "uniPlatform": "web",
            "uniCompilerVersion": "5.38", "uniRuntimeVersion": "5.38",
            "browserName": "chrome", "browserVersion": "159.0.0.0"}


def call_cloud(function_name, body, timeout=25):
    ts = str(int(time.time() * 1000))
    rid = str(uuid.uuid4())
    headers = {
        "x-from-app-id": APP_ID, "x-from-env-id": SPACE_ID, "x-to-env-id": SPACE_ID,
        "x-from-instance-id": ts, "x-from-function-name": function_name,
        "x-to-function-name": function_name, "x-client-timestamp": ts,
        "x-alipay-source": "client", "x-request-id": rid,
        "x-alipay-callid": rid, "x-trace-id": rid,
        "Content-Type": "application/json",
    }
    payload = json.dumps(body, ensure_ascii=False, separators=(",", ":"))
    signed_str = ";".join(SIGNED_KEYS)
    header_block = "".join(k.lower() + ":" + headers.get(k, "") + "\n" for k in SIGNED_KEYS)
    canonical = ("POST" + "\n" + "/functions/invokeFunction" + "\n" + "" + "\n"
                 + header_block + "\n" + signed_str + "\n" + _sha256(payload) + "\n")
    string_to_sign = "HMAC-SHA256\n" + ts + "\n" + _sha256(canonical) + "\n"
    signature = hmac.new(SECRET_KEY.encode(), string_to_sign.encode(), hashlib.sha256).hexdigest()
    headers["Authorization"] = ("HMAC-SHA256 Credential=" + ACCESS_KEY
                                + ", SignedHeaders=" + signed_str
                                + ", Signature=" + signature)
    try:
        r = S.post(ENDPOINT + "/functions/invokeFunction",
                   data=payload.encode(), headers=headers, timeout=timeout)
        try:
            return r.status_code, r.json()
        except Exception:
            return r.status_code, {"_raw": r.text[:300]}
    except Exception as e:
        return -1, {"_err": str(e)[:200]}


def log(msg):
    print("[%s] %s" % (time.strftime("%H:%M:%S"), msg), flush=True)


def login(mobile, password):
    sc, js = call_cloud("uni-id-co", {
        "method": "login",
        "params": [{"mobile": mobile, "password": password}],
        "clientInfo": client_info(),
    })
    if js.get("errCode") == 0 and js.get("newToken"):
        return js["newToken"]["token"], js.get("uid")
    return None, (js.get("errMsg") or js.get("errDetail") or str(js)[:150])


def cloud(fn, method, params, token):
    body = {"method": method, "params": params,
            "clientInfo": client_info(), "uniIdToken": token}
    return call_cloud(fn, body)[1]


def turbo_post(path, body):
    try:
        r = S.post(TURBO_BASE + path, json=body, timeout=20)
        return r.status_code, r.text[:200]
    except Exception as e:
        return -1, str(e)[:150]


def _video_cfg():
    try:
        limit = int(os.getenv("KZCT_VIDEO_LIMIT") or 30)
    except ValueError:
        limit = 30
    try:
        wait = int(os.getenv("KZCT_VIDEO_WAIT") or 30)
    except ValueError:
        wait = 30
    return max(1, limit), max(5, wait)


def do_interstitial(times=1, gap=30):
    """模拟插屏广告：request/cp → show/cp（防封号用的真实用户行为）"""
    base = {"placementId": TURBO_CP_PID, "appid": TURBO_APPID,
            "secret": TURBO_SECRET, "deviceId": TURBO_DEVICE}
    ok = 0
    for i in range(times):
        sc1, _ = turbo_post("/api/app/statement/request/cp", base)
        time.sleep(2)
        sc2, _ = turbo_post("/api/app/statement/show/cp", base)
        if sc1 == 200 and sc2 == 200:
            ok += 1
        log("  插屏 %d/%d  request=%s show=%s" % (i + 1, times, sc1, sc2))
        if i + 1 < times:
            time.sleep(gap)
    return ok


def do_video_task(tok, uid, limit=30, wait=30):
    """看视频任务：模拟 TurboAd 激励视频 request → show → reward 上报。"""
    done = 0
    target = 30
    js = cloud("marketing-co", "getTaskList", [], tok)
    if js.get("errCode") == 0:
        for t in (js.get("data") or {}).get("tasks") or []:
            if t.get("task_type") == "video":
                done = t.get("completed") or 0
                target = t.get("target_count") or 30
    log("看视频任务进度 %d/%d" % (done, target))
    need = min(limit, max(0, target - done))
    if need <= 0:
        log("看视频任务已完成，跳过")
        return done

    base = {"placementId": TURBO_PID, "appid": TURBO_APPID,
            "secret": TURBO_SECRET, "deviceId": TURBO_DEVICE}
    ok = 0
    for i in range(need):
        sc1, t1 = turbo_post("/api/app/statement/request/reward", base)
        time.sleep(1)
        sc2, t2 = turbo_post("/api/app/statement/show/reward", base)
        time.sleep(1)
        sc3, t3 = turbo_post("/api/sdk/reward/v2/self/" + TURBO_PID, {
            "user_custom_data": TURBO_TASK_DATA,
            "network_id": TURBO_NETWORK_ID,
            "device_id": "",
            "user_id": uid,
            "anythink_reward_fallback": 1,
        })
        if sc3 == 200:
            ok += 1
        log("  看视频 %d/%d  request=%s show=%s reward=%s  等 %ds" % (i + 1, need, sc1, sc2, sc3, wait))
        if i + 1 < need:
            time.sleep(wait)
        # 每看 5 个视频穿插 1 次插屏广告（模拟真实用户，防封号）
        if (i + 1) % 5 == 0 and i + 1 < need:
            try:
                do_interstitial(1, wait)
            except Exception as e:
                log("  插屏异常: %r" % e)

    js = cloud("marketing-co", "getTaskList", [], tok)
    if js.get("errCode") == 0:
        for t in (js.get("data") or {}).get("tasks") or []:
            if t.get("task_type") == "video":
                log("看视频任务完成: %s/%s" % (t.get("completed"), t.get("target_count")))
    return ok


def run_account(mobile, password, do_listen=True, do_video=True):
    log("=" * 50)
    log("账号 %s" % mobile)
    tok, uid = login(mobile, password)
    if not tok:
        log("登录失败: %s" % uid)
        return False
    log("登录成功 uid=%s" % uid)

    # 1. 任务列表（看视频任务进度）
    js = cloud("marketing-co", "getTaskList", [], tok)
    if js.get("errCode") == 0:
        for t in (js.get("data") or {}).get("tasks") or []:
            log("任务[%s] %s 完成 %s/%s 奖励%s" % (
                t.get("task_type"), t.get("title"), t.get("completed"),
                t.get("target_count"), t.get("reward_amount")))
    else:
        log("getTaskList 失败: %s" % str(js)[:120])

    # 2. 听歌任务
    if do_listen:
        st = cloud("marketing-co", "getIdleTaskStatus", [], tok)
        state = ((st.get("data") or {}).get("state") if st.get("errCode") == 0 else None)
        log("听歌任务当前状态: %s" % state)
        if state != "running":
            r = cloud("marketing-co", "startIdleTask", [], tok)
            if r.get("errCode") == 0:
                log("听歌任务已开启")
            else:
                log("听歌任务开启失败: %s" % str(r)[:150])
        else:
            log("听歌任务已在运行，跳过")
        st2 = cloud("marketing-co", "getIdleTaskStatus", [], tok)
        d = st2.get("data") or {}
        if st2.get("errCode") == 0:
            log("听歌状态: %s 已到账 %s 元 曲目 %s" % (
                d.get("state"), d.get("reward_yuan"), d.get("task_count")))

    # 3. 看视频任务（TurboAd reward 上报）
    if do_video:
        try:
            v_limit, v_wait = _video_cfg()
            do_video_task(tok, uid, limit=v_limit, wait=v_wait)
        except Exception as e:
            log("看视频任务异常: %r" % e)
    return True


def main():
    raw = (os.getenv("KZCT") or os.getenv("KZCT_ACCOUNTS") or "").strip()
    if not raw:
        print("未配置 KZCT（格式：手机号#密码&手机号#密码）")
        return 1
    do_listen = (os.getenv("KZCT_DO_LISTEN") or "1").strip() not in ("0", "false", "no")
    do_video = (os.getenv("KZCT_DO_VIDEO") or "1").strip() not in ("0", "false", "no")
    ok = 0
    for chunk in raw.replace("\n", "&").split("&"):
        chunk = chunk.strip()
        if not chunk or "#" not in chunk:
            continue
        mobile, _, pwd = chunk.partition("#")
        try:
            if run_account(mobile.strip(), pwd.strip(), do_listen, do_video):
                ok += 1
        except Exception as e:
            log("账号 %s 异常: %r" % (mobile, e))
        time.sleep(2)
    log("完成 %d 个账号" % ok)
    return 0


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