// 当前脚本来自于 http://script.345yun.cn 脚本库下载！
// 当前脚本来自于 http://2.345yun.cn 脚本库下载！
// 当前脚本来自于 http://2.345yun.cc 脚本库下载！
// 脚本库官方QQ群1群: 429274456
// 脚本库官方QQ群2群: 1077801222
// 脚本库官方QQ群3群: 433030897
// 脚本库中的所有脚本文件均来自热心网友上传和互联网收集。
// 脚本库仅提供文件上传和下载服务，不提供脚本文件的审核。
// 您在使用脚本库下载的脚本时自行检查判断风险。
// 所涉及到的 账号安全、数据泄露、设备故障、软件违规封禁、财产损失等问题及法律风险，与脚本库无关！均由开发者、上传者、使用者自行承担。

#!/usr/bin/env node
/**
 * 数智AI助手 (app.shuzhiai.vip) 青龙脚本
 * 流程：账号密码登录 → 每日签到 → 观看广告领积分
 * 入口地址:http://app.shuzhiai.vip/user/reg/u/329861.html
 * 青龙环境变量（任选其一）：
 *   SHUZHI_ACCOUNTS 或 shuzhiai 或 shuzhi
 *   格式（多账号用换行分隔）：
 *     手机号#密码
 *     备注#手机号#密码
 *
 * 可选环境变量：
 *   SHUZHI_ENABLE_SIGN=false     关闭每日签到（/user/newsignup）
 *   SHUZHI_ENABLE_AD=false      关闭观看广告领积分（ad_reward_more.php）
 *   SHUZHI_AD_MAX=10            每日观看广告次数上限（默认 10 次，每次 0.1 积分，共 1.0 积分）
 *   SHUZHI_WATCH_TIME=45        上报的观看时长（秒，默认 40-55 随机）
 *   SHUZHI_AD_INTERVAL=1200     两次广告领奖之间的基础间隔（毫秒，默认 1200，会自动叠加观看时长）
 *   SHUZHI_AD_GAP=0             两次广告之间的等待秒数（默认 0 = 自动按观看时长 + 4~8 秒）
 *
 * 示例：
 *   SHUZHI_ACCOUNTS="13800138000#mypassword"
 */

const http = require('http');
const https = require('https');
const { URL } = require('url');

const BASE = 'http://app.shuzhiai.vip';
const UA =
  'Mozilla/5.0 (Linux; Android 10; M2007J17C Build/QKQ1.200628.002; wv) ' +
  'AppleWebKit/537.36 (KHTML, like Gecko) Version/4.0 Chrome/87.0.4280.101 Mobile Safari/537.36 ' +
  'LT-APP/48/121/YM-RT/';

const REQUEST_TIMEOUT = 15000;
const ENABLE_SIGN = String(process.env.SHUZHI_ENABLE_SIGN || 'true').toLowerCase() !== 'false';
const ENABLE_AD = String(process.env.SHUZHI_ENABLE_AD || 'true').toLowerCase() !== 'false';
const AD_MAX_COUNT = Math.max(1, parseInt(process.env.SHUZHI_AD_MAX || '10', 10) || 10);
const AD_INTERVAL = Math.max(300, parseInt(process.env.SHUZHI_AD_INTERVAL || '1200', 10) || 1200);
const AD_WATCH_TIME_ENV = parseInt(process.env.SHUZHI_WATCH_TIME || '0', 10) || 0;
const AD_GAP_ENV = parseInt(process.env.SHUZHI_AD_GAP || '0', 10) || 0;

/* ---------------------------- Cookie Jar ---------------------------- */

class CookieJar {
  constructor() {
    this.cookies = Object.create(null);
  }

  /** 从响应头中收集 Set-Cookie */
  setFromResponse(setCookie) {
    if (!setCookie) return;
    const list = Array.isArray(setCookie) ? setCookie : [setCookie];
    for (const raw of list) {
      const first = String(raw).split(';')[0];
      const eq = first.indexOf('=');
      if (eq <= 0) continue;
      const name = first.slice(0, eq).trim();
      const value = first.slice(eq + 1).trim();
      this.cookies[name] = value;
    }
  }

  getHeader() {
    return Object.keys(this.cookies)
      .map((k) => `${k}=${this.cookies[k]}`)
      .join('; ');
  }
}

/* ---------------------------- HTTP 工具 ---------------------------- */

function request(method, url, { headers = {}, body = null, jar = null, followRedirect = false } = {}) {
  return new Promise((resolve, reject) => {
    const target = new URL(url);
    const lib = target.protocol === 'https:' ? https : http;
    const reqHeaders = {
      Host: target.host,
      Connection: 'keep-alive',
      'User-Agent': UA,
      Accept: 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
      'Accept-Language': 'zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7',
      'X-Requested-With': 'com.bt.toysmodel.bdu',
      ...headers,
    };
    if (jar) {
      const cookieHeader = jar.getHeader();
      if (cookieHeader) reqHeaders.Cookie = cookieHeader;
    }
    if (body !== null) {
      reqHeaders['Content-Length'] = Buffer.byteLength(body);
    }

    const req = lib.request(
      {
        protocol: target.protocol,
        hostname: target.hostname,
        port: target.port || (target.protocol === 'https:' ? 443 : 80),
        path: target.pathname + target.search,
        method,
        headers: reqHeaders,
        timeout: REQUEST_TIMEOUT,
      },
      (res) => {
        if (jar) jar.setFromResponse(res.headers['set-cookie']);

        const chunks = [];
        res.on('data', (c) => chunks.push(c));
        res.on('end', () => {
          const text = Buffer.concat(chunks).toString('utf8');

          if (
            followRedirect &&
            res.statusCode >= 300 &&
            res.statusCode < 400 &&
            res.headers.location
          ) {
            const next = new URL(res.headers.location, url).toString();
            resolve(
              request('GET', next, {
                headers: { Referer: url },
                jar,
                followRedirect: true,
              })
            );
            return;
          }

          resolve({
            status: res.statusCode,
            headers: res.headers,
            text,
          });
        });
      }
    );

    req.on('timeout', () => {
      req.destroy(new Error(`请求超时: ${method} ${url}`));
    });
    req.on('error', reject);

    if (body !== null) req.write(body);
    req.end();
  });
}

function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

/* ---------------------------- 业务逻辑 ---------------------------- */

/**
 * 访问首页获取初始 PHPSESSID
 */
async function initSession(jar) {
  await request('GET', `${BASE}/`, {
    jar,
    followRedirect: false,
  });
  if (!jar.cookies.PHPSESSID) {
    throw new Error('未能获取 PHPSESSID');
  }
}

/**
 * 账号密码登录
 * POST /user/login  body: username=xxx&pwd=xxx
 */
async function login(jar, username, password) {
  const form =
    `username=${encodeURIComponent(username)}&pwd=${encodeURIComponent(password)}`;

  const res = await request('POST', `${BASE}/user/login`, {
    jar,
    body: form,
    headers: {
      Accept: 'application/json, text/javascript, */*; q=0.01',
      'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
      Origin: BASE,
      Referer: `${BASE}/User/login.html`,
      'X-Requested-With': 'XMLHttpRequest',
    },
  });

  let data;
  try {
    data = JSON.parse(res.text);
  } catch (e) {
    throw new Error(`登录响应非 JSON: HTTP ${res.status} ${res.text.slice(0, 120)}`);
  }

  const info = String(data.info || '');
  // status=1 登录成功；status=0 且提示“已经登录了”也视为有效登录态
  if (Number(data.status) === 1 || /已经登录/.test(info)) {
    return { ok: true, info };
  }
  return { ok: false, info: info || `未知错误: ${res.text.slice(0, 120)}` };
}

/* ---------------------- 每日签到 (user/newsignup) ---------------------- */

/**
 * 解析页面中的 alert('xxx') 提示文本
 */
function extractAlertMessage(html) {
  const m = String(html || '').match(/alert\(\s*['"]([^'"]*)['"]\s*\)/);
  return m ? m[1].trim() : '';
}

/**
 * 每日签到：
 *   1) 先访问 /user/qd.html（签到页）
 *   2) 再访问 /user/newsignup（签到接口，GET）
 *   返回 alert 提示：
 *     - 签到成功！奖励2积分
 *     - 今日已签到，请明天再来！
 */
async function doSignIn(jar) {
  try {
    await request('GET', `${BASE}/user/qd.html`, {
      jar,
      headers: { Referer: `${BASE}/user/index` },
    });
  } catch (e) {
    // 页面失败不影响后续签到
  }

  await sleep(400 + Math.floor(Math.random() * 300));

  const res = await request('GET', `${BASE}/user/newsignup`, {
    jar,
    headers: {
      Accept:
        'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
      Referer: `${BASE}/user/qd.html`,
      'Upgrade-Insecure-Requests': '1',
    },
  });

  const msg = extractAlertMessage(res.text);
  if (msg) {
    const success = /签到成功/.test(msg);
    const already = /已签到|明天再来/.test(msg);
    return { ok: true, success, already, msg };
  }

  const stripped = String(res.text || '').replace(/<[^>]+>/g, ' ').replace(/\s+/g, ' ').trim();
  return { ok: false, msg: stripped.slice(0, 100) || `HTTP ${res.status}` };
}

/* ---------------------- 观看广告领积分 (qd_sign_more.php) ---------------------- */

/**
 * 从首页 HTML 中解析当前登录账号的 uid
 * 首页内含 /qd_sign_more.php?uid=xxxx 链接
 */
async function fetchUid(jar) {
  const res = await request('GET', `${BASE}/Index/index.html`, {
    jar,
    headers: { Referer: `${BASE}/` },
  });
  const html = res.text || '';
  const patterns = [
    /\/qd_sign_more\.php\?uid=(\d+)/,
    /\/chat\.php\?uid=(\d+)/,
    /[?&]uid=(\d+)/,
  ];
  for (const re of patterns) {
    const m = html.match(re);
    if (m) return m[1];
  }
  // 回退：登录接口若返回了 uid 字段
  return null;
}

/**
 * 访问广告领奖页（建立页面会话，等价于 APP 打开页面）
 * GET /qd_sign_more.php?uid=xxx
 */
async function visitAdPage(jar, uid) {
  const url = `${BASE}/qd_sign_more.php?uid=${encodeURIComponent(uid)}`;
  await request('GET', url, {
    jar,
    headers: {
      Accept:
        'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
      'Upgrade-Insecure-Requests': '1',
      Referer: url,
    },
  });
}

/**
 * 上报观看广告奖励
 * GET /ad_reward_more.php?uid=xxx&watch_time=xx
 * 成功返回: {"code":1,"msg":"观看视频成功，获得0.1积分！","reward":0.1,"balance":"0.20","today_count":2,"watch_time":47}
 */
async function adReward(jar, uid, watchTime) {
  const url =
    `${BASE}/ad_reward_more.php?uid=${encodeURIComponent(uid)}` +
    `&watch_time=${encodeURIComponent(watchTime)}`;

  const res = await request('GET', url, {
    jar,
    headers: {
      Accept: 'application/json, text/javascript, */*; q=0.01',
      'X-Requested-With': 'XMLHttpRequest',
      Referer: `${BASE}/qd_sign_more.php?uid=${uid}`,
    },
  });

  let data = null;
  try {
    data = JSON.parse(res.text);
  } catch (e) {
    return {
      ok: false,
      msg: `响应非 JSON: HTTP ${res.status} ${String(res.text || '').slice(0, 120)}`,
    };
  }
  return { ok: Number(data.code) === 1, data };
}

/**
 * 循环刷广告领积分，直到接口返回失败 / 达到每日上限 / 达到最大次数
 */
async function runAdRewards(jar, label) {
  const summary = { count: 0, reward: 0, balance: '', todayCount: 0, msg: '' };

  let uid = await fetchUid(jar);
  if (!uid) {
    console.log(`[${label}] ⚠️ 未能解析 uid，跳过广告领奖`);
    summary.msg = '未能解析 uid';
    return summary;
  }
  console.log(`[${label}] 🆔 当前 uid: ${uid}`);

  await sleep(600);
  await visitAdPage(jar, uid);
  await sleep(800);

  let lastRewardAt = 0;
  let done = 0;
  let guard = 0;

  while (done < AD_MAX_COUNT && guard < AD_MAX_COUNT + 5) {
    guard += 1;

    const watchTime =
      AD_WATCH_TIME_ENV > 0
        ? AD_WATCH_TIME_ENV
        : 40 + Math.floor(Math.random() * 16); // 40~55 秒，抓包为 46/47

    // 两次领奖之间必须留足“观看时长”，否则服务端提示“视频奖励已经领取，请勿重复操作”
    if (lastRewardAt > 0) {
      const needSec = AD_GAP_ENV > 0 ? AD_GAP_ENV : watchTime + 4 + Math.floor(Math.random() * 5);
      const waitMs = lastRewardAt + needSec * 1000 - Date.now() + AD_INTERVAL;
      if (waitMs > 0) {
        console.log(`[${label}] ⏳ 等待 ${Math.ceil(waitMs / 1000)}s 后观看下一次广告...`);
        await sleep(waitMs);
      }
      // 模拟 App 重新进入广告页
      try {
        await visitAdPage(jar, uid);
      } catch (e) {}
      await sleep(500 + Math.floor(Math.random() * 500));
    }

    let r;
    try {
      r = await adReward(jar, uid, watchTime);
    } catch (e) {
      console.log(`[${label}] ⚠️ 广告请求异常: ${e.message}`);
      summary.msg = e.message;
      break;
    }

    if (!r.ok) {
      const errMsg = r.data
        ? String(r.data.msg || r.data.info || r.data.message || JSON.stringify(r.data))
        : r.msg;
      // 冷却未到：等服务端解除后再试
      if (/重复|已领取|已领|太快/.test(errMsg) && guard < AD_MAX_COUNT + 5) {
        console.log(`[${label}] ⏸️ ${errMsg}，等待 30s 后重试`);
        await sleep(30000);
        try {
          await visitAdPage(jar, uid);
        } catch (e) {}
        await sleep(800);
        continue;
      }
      console.log(`[${label}] 🛑 停止: ${errMsg}`);
      summary.msg = errMsg;
      break;
    }

    const d = r.data;
    done += 1;
    summary.count += 1;
    summary.reward = Number((summary.reward + (Number(d.reward) || 0)).toFixed(2));
    summary.balance = String(d.balance !== undefined ? d.balance : summary.balance);
    summary.todayCount = Number(d.today_count || summary.todayCount);
    lastRewardAt = Date.now();

    console.log(
      `[${label}] 📺 第 ${done} 次观看(${watchTime}s)成功: +${d.reward} 积分 | 余额 ${d.balance} | 今日第 ${d.today_count} 次`
    );

    // 达到每日领取上限（每次 0.1 积分，每日共计 1.0 积分）
    if (AD_MAX_COUNT <= summary.todayCount) break;
    if (d.reward !== undefined && Number(d.reward) === 0) break;
  }

  return summary;
}

/* ---------------------------- 账号解析 ---------------------------- */

function parseAccounts() {
  const raw =
    process.env.SHUZHI_ACCOUNTS ||
    process.env.shuzhiai ||
    process.env.shuzhi ||
    process.env.SHUZHI ||
    '';

  const accounts = [];
  for (const line of String(raw).split(/\r?\n/)) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith('#')) continue;

    // 支持分隔符： # 、 & 、 ----
    const parts = trimmed
      .split(/#|&|----/)
      .map((s) => s.trim())
      .filter(Boolean);

    if (parts.length < 2) {
      console.log(`[跳过] 账号格式不正确: ${trimmed}`);
      continue;
    }

    let username;
    let password;
    let remark = '';
    if (parts.length === 2) {
      [username, password] = parts;
    } else {
      // 备注#账号#密码（也兼容多余备注字段）
      remark = parts.slice(0, parts.length - 2).join('#');
      username = parts[parts.length - 2];
      password = parts[parts.length - 1];
    }

    if (!username || !password) continue;
    accounts.push({ remark, username, password });
  }
  return accounts;
}

function maskUser(u) {
  const s = String(u);
  if (s.length <= 4) return '****';
  if (s.length <= 8) return s.slice(0, 2) + '****' + s.slice(-2);
  return s.slice(0, 3) + '****' + s.slice(-4);
}

/* ---------------------------- 主流程 ---------------------------- */

async function runAccount(acc) {
  const jar = new CookieJar();
  const label = `${acc.remark ? acc.remark + ' ' : ''}${maskUser(acc.username)}`;

  try {
    await initSession(jar);
    console.log(`[${label}] 会话初始化成功 (PHPSESSID=${jar.cookies.PHPSESSID.slice(0, 6)}***)`);

    await sleep(500);

    const loginRes = await login(jar, acc.username, acc.password);
    if (!loginRes.ok) {
      console.log(`[${label}] ❌ 登录失败: ${loginRes.info}`);
      return { label, ok: false, message: loginRes.info };
    }
    console.log(`[${label}] ✅ ${loginRes.info}`);

    let signResult = null;
    if (ENABLE_SIGN) {
      await sleep(600);
      try {
        signResult = await doSignIn(jar);
        console.log(`[${label}] 📅 签到: ${signResult.msg || '无返回'}`);
      } catch (e) {
        signResult = { ok: false, msg: e.message };
        console.log(`[${label}] ⚠️ 签到异常: ${e.message}`);
      }
    }

    let adSummary = null;
    if (ENABLE_AD) {
      await sleep(800);
      adSummary = await runAdRewards(jar, label);
    }

    return { label, ok: true, message: loginRes.info, adSummary, signResult };
  } catch (e) {
    console.log(`[${label}] ❌ 执行异常: ${e.message}`);
    return { label, ok: false, message: e.message };
  }
}

(async function main() {
  console.log('================ 数智AI助手 青龙脚本开始 ================');
  const accounts = parseAccounts();

  if (!accounts.length) {
    console.log('❌ 未配置账号。请在青龙环境变量中设置 SHUZHI_ACCOUNTS，格式: 手机号#密码（多账号换行）');
    process.exit(0);
  }

  const results = [];
  for (let i = 0; i < accounts.length; i++) {
    const acc = accounts[i];
    console.log(`\n--- 第 ${i + 1}/${accounts.length} 个账号 ---`);
    results.push(await runAccount(acc));
    if (i < accounts.length - 1) await sleep(1000);
  }

  const okCount = results.filter((r) => r.ok).length;
  console.log('\n================ 执行结果汇总 ================');
  for (const r of results) {
    let adPart = '';
    if (r.adSummary) {
      adPart =
        r.adSummary.count > 0
          ? ` | 广告: 成功${r.adSummary.count}次 共+${r.adSummary.reward}分${r.adSummary.balance ? ` 余额${r.adSummary.balance}` : ''}`
          : ` | 广告: 0次${r.adSummary.msg ? ` (${r.adSummary.msg})` : ''}`;
    }
    const signPart = r.signResult ? ` | 签到: ${r.signResult.msg || '无返回'}` : '';
    console.log(
      `${r.ok ? '✅' : '❌'} ${r.label}: ${r.message}${signPart}${adPart}`
    );
  }
  console.log(`共 ${results.length} 个账号，成功 ${okCount} 个，失败 ${results.length - okCount} 个`);
  console.log('================ 数智AI助手 青龙脚本结束 ================');
})().catch((e) => {
  console.error('脚本致命错误:', e);
  process.exitCode = 1;
});


// 当前脚本来自于 http://script.345yun.cn 脚本库下载！
// 当前脚本来自于 http://2.345yun.cn 脚本库下载！
// 当前脚本来自于 http://2.345yun.cc 脚本库下载！
// 脚本库官方QQ群1群: 429274456
// 脚本库官方QQ群2群: 1077801222
// 脚本库官方QQ群3群: 433030897
// 脚本库中的所有脚本文件均来自热心网友上传和互联网收集。
// 脚本库仅提供文件上传和下载服务，不提供脚本文件的审核。
// 您在使用脚本库下载的脚本时自行检查判断风险。
// 所涉及到的 账号安全、数据泄露、设备故障、软件违规封禁、财产损失等问题及法律风险，与脚本库无关！均由开发者、上传者、使用者自行承担。