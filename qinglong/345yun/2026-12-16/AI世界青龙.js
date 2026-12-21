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

/*
 * 注册地址：https://aiworld.start0699.top#/register?inviter=9SER2SBH
 * ======================================================================
 * AI世界 · 青龙脚本（Node.js 版）
 * 依赖：Node.js >= 14，零第三方库（原生 https / http / net / tls / zlib / crypto）
 *
 * 任务（由 AIW_TASK 指定，默认 daily）：
 *   daily  每日任务   -> 协议上报刷满当日看广告次数（每次 +0.5 算力），
 *                       全部看完后自动收取 XQ（需已实名）
 *   server 领取服务器 -> 收取已质押服务器的产出
 *   assets 查询资产   -> 读取算力 / XQ / 金币 / 实名状态
 *
 * 环境变量：
 *   AIW                必填  账号，格式 手机号----密码（中间 4 个短横线）
 *                            多账号用 & 或换行分隔
 *   AIW_CONCURRENCY    选填  并发数，默认 2
 *   AIW_DELAY_MIN      选填  看广告间隔下限（秒），默认 5
 *   AIW_DELAY_MAX      选填  看广告间隔上限（秒），默认 30
 *   AIW_CHANNELS       选填  广告渠道 network_id，默认 8,28,29
 *   AIW_PROXY_API      选填  代理提取接口，留空则直连
 *   AIW_PROXY_TYPE     选填  auto | http | socks5，默认 auto（先 http 再 socks5）
 *   AIW_TASK           选填  daily | server | assets，默认 daily
 *
 * 代理口径：单号单 IP，整轮不换；中途失效如实记失败，不偷偷换 IP。
 * ======================================================================
 * 注册地址：https://aiworld.start0699.top#/register?inviter=9SER2SBH
 */

/* ================================================================
 *  ★★★★★  账号密码就填在下面这一行  ★★★★★
 *    格式：手机号----密码（中间是 4 个短横线），多账号用 & 或换行分隔
 *    例：   AIW_ACCOUNTS_RAW = '账号----密码&账号----密码'
 *    说明：青龙面板「环境变量」里配了 AIW 的话，这里可以留空（环境变量优先）
 * ================================================================ */
const AIW_ACCOUNTS_RAW = '';

const https = require('https');
const http = require('http');
const net = require('net');
const tls = require('tls');
const zlib = require('zlib');
const crypto = require('crypto');

/* ============================ 固定参数 ============================ */
const BASE = 'https://aiworld.start0699.top/api';
const AWARD_URL = 'https://callback.turbo.top/api/sdk/reward/v2/self/48776801';
const APP_VER = '1.0.5';
const UA = 'Dalvik/2.1.0 (Linux; U; Android 9; 25102RKBEC Build/PQ3A.190705.09211140)';
const TIMEOUT = 20000;
const DAILY_TASK = 'daily_task';
const PROXY_MAX_TRY = 4;

/* ============================ 环境变量 ============================ */
function env(key, def) {
    const v = process.env[key];
    if (v === undefined || v === null || String(v).trim() === '') return def;
    return String(v).trim();
}
function envInt(key, def) {
    const n = parseInt(env(key, ''), 10);
    return isNaN(n) ? def : n;
}
function parseChannels() {
    const raw = env('AIW_CHANNELS', '8,28,29').replace(/，/g, ',');
    const out = [];
    raw.split(',').forEach((part) => {
        const s = part.trim();
        if (/^\d+$/.test(s)) {
            const n = parseInt(s, 10);
            if (out.indexOf(n) < 0) out.push(n);
        }
    });
    return out.length ? out : [8, 28, 29];
}

const CFG = {
    accountsRaw: env('AIW', '') || env('AIWORLD', '') || AIW_ACCOUNTS_RAW,
    concurrency: Math.max(1, Math.min(20, envInt('AIW_CONCURRENCY', 2))),
    delayMin: Math.max(1, envInt('AIW_DELAY_MIN', 5)),
    delayMax: Math.max(1, envInt('AIW_DELAY_MAX', 30)),
    channels: parseChannels(),
    proxyApi: env('AIW_PROXY_API', ''),
    proxyType: (env('AIW_PROXY_TYPE', 'auto') || 'auto').toLowerCase(),
    task: (env('AIW_TASK', 'daily') || 'daily').toLowerCase(),
};
if (CFG.delayMax < CFG.delayMin) {
    const a = CFG.delayMin;
    CFG.delayMin = CFG.delayMax;
    CFG.delayMax = a;
}
if (['auto', 'http', 'socks5'].indexOf(CFG.proxyType) < 0) CFG.proxyType = 'auto';

/* ============================ 日志 ============================ */
const LOG_BUFFER = [];

function ts() {
    const d = new Date();
    const p = (n) => (n < 10 ? '0' + n : '' + n);
    return p(d.getHours()) + ':' + p(d.getMinutes()) + ':' + p(d.getSeconds());
}
function log(msg, idx) {
    let line = '[' + ts() + '] ';
    if (idx) line += '[' + idx + '] ';
    line += msg;
    LOG_BUFFER.push(line);
    if (LOG_BUFFER.length > 800) LOG_BUFFER.shift();
    console.log(line);
}

/* ============================ 工具 ============================ */
function md5Hex(s) {
    return crypto.createHash('md5').update(String(s), 'utf8').digest('hex');
}
// 每个账号各自固定一个设备号（16 位小写 hex），与 AutoJs 版一致
function buildDeviceId(account) {
    return md5Hex('aiworld:' + String(account)).substring(0, 16);
}
function mask(account) {
    const a = String(account || '');
    if (a.length <= 7) return a;
    return a.substring(0, 3) + '****' + a.substring(a.length - 4);
}
function num(v, n) {
    const d = (n === undefined ? 2 : n);
    if (v === null || v === undefined || v === '') return '0';
    const x = Number(v);
    if (isNaN(x)) return '0';
    return x.toFixed(d);
}
function randInt(lo, hi) {
    return lo + Math.floor(Math.random() * (hi - lo + 1));
}
function randomDelaySec() {
    if (CFG.delayMax <= CFG.delayMin) return CFG.delayMin;
    return randInt(CFG.delayMin, CFG.delayMax);
}
function randomChannel() {
    return CFG.channels[randInt(0, CFG.channels.length - 1)];
}
function sleep(ms) {
    return new Promise((r) => setTimeout(r, ms));
}
// 账号格式：手机号----密码（4 个短横线），多账号 & 或换行分隔
function parseAccounts(raw) {
    const out = [];
    String(raw || '').replace(/\r/g, '').split(/[\n&]+/).forEach((part) => {
        const s = part.trim();
        if (!s) return;
        const i = s.indexOf('----');
        if (i > 0) {
            const acc = s.substring(0, i).trim();
            const pwd = s.substring(i + 4).trim();
            if (acc && pwd) out.push({ account: acc, password: pwd });
        }
    });
    return out;
}
function codeOf(r) {
    if (!r || !r.json || typeof r.json !== 'object' || Array.isArray(r.json)) return '';
    if (r.json.code === undefined || r.json.code === null) return '';
    return String(r.json.code);
}
function msgOf(r) {
    if (!r) return '空响应';
    if (r.error) return r.error;
    if (r.json && typeof r.json === 'object' && !Array.isArray(r.json)) {
        return String(r.json.msg || r.json.message || '');
    }
    return 'HTTP ' + r.http;
}
function dataOf(r) {
    if (!r || !r.json || typeof r.json !== 'object') return {};
    return r.json.data && typeof r.json.data === 'object' ? r.json.data : {};
}

/* ============================ 代理通道 ============================ */
const PROXY_CACHE = { type: '' };

function parseProxy(addr) {
    const s = String(addr || '').replace(/^[a-zA-Z0-9]+:\/\//, '');
    const at = s.lastIndexOf('@');
    const auth = at >= 0 ? s.substring(0, at) : '';
    const hostPort = at >= 0 ? s.substring(at + 1) : s;
    const i = hostPort.lastIndexOf(':');
    const host = i > 0 ? hostPort.substring(0, i) : hostPort;
    const port = i > 0 ? parseInt(hostPort.substring(i + 1), 10) : 0;
    let user = '';
    let pass = '';
    if (auth) {
        const j = auth.indexOf(':');
        user = decodeURIComponent(j >= 0 ? auth.substring(0, j) : auth);
        pass = j >= 0 ? decodeURIComponent(auth.substring(j + 1)) : '';
    }
    return { host: host, port: port, user: user, pass: pass };
}

// HTTP 代理：CONNECT 隧道
function openHttpTunnel(targetHost, targetPort, proxyAddr, timeoutMs) {
    return new Promise((resolve, reject) => {
        const p = parseProxy(proxyAddr);
        const headers = { Host: targetHost + ':' + targetPort };
        if (p.user) {
            headers['Proxy-Authorization'] = 'Basic ' +
                Buffer.from(p.user + ':' + p.pass, 'utf8').toString('base64');
        }
        const req = http.request({
            host: p.host, port: p.port, method: 'CONNECT',
            path: targetHost + ':' + targetPort, headers: headers, timeout: timeoutMs,
        });
        let settled = false;
        const fail = (e) => {
            if (settled) return;
            settled = true;
            try { req.destroy(); } catch (x) { }
            reject(e instanceof Error ? e : new Error(String(e)));
        };
        req.on('connect', (res, socket) => {
            if (settled) { try { socket.destroy(); } catch (x) { } return; }
            settled = true;
            if (res.statusCode === 200) {
                resolve(socket);
            } else {
                try { socket.destroy(); } catch (x) { }
                reject(new Error('代理 CONNECT 返回 ' + res.statusCode));
            }
        });
        req.on('timeout', () => fail(new Error('代理连接超时')));
        req.on('error', fail);
        req.end();
    });
}

// SOCKS5 代理：握手（支持无认证 / 用户名密码）
function openSocks5Tunnel(targetHost, targetPort, proxyAddr, timeoutMs) {
    return new Promise((resolve, reject) => {
        const p = parseProxy(proxyAddr);
        const socket = net.connect({ host: p.host, port: p.port });
        let done = false;
        let stage = 'greet';
        let buf = Buffer.alloc(0);

        const fail = (e) => {
            if (done) return;
            done = true;
            try { socket.destroy(); } catch (x) { }
            reject(e instanceof Error ? e : new Error(String(e)));
        };
        const ok = () => {
            if (done) return;
            done = true;
            try { socket.setTimeout(0); } catch (x) { }
            resolve(socket);
        };
        const need = (n) => buf.length >= n;
        const take = (n) => {
            const r = buf.slice(0, n);
            buf = buf.slice(n);
            return r;
        };

        socket.setTimeout(timeoutMs);
        socket.on('timeout', () => fail(new Error('SOCKS5 超时')));
        socket.on('error', fail);
        socket.on('close', () => fail(new Error('SOCKS5 连接被关闭')));
        socket.on('connect', () => {
            const methods = p.user ? [0x00, 0x02] : [0x00];
            socket.write(Buffer.concat([Buffer.from([0x05, methods.length]), Buffer.from(methods)]));
        });

        function sendRequest() {
            const hostBuf = Buffer.from(targetHost, 'utf8');
            const portBuf = Buffer.alloc(2);
            portBuf.writeUInt16BE(targetPort, 0);
            socket.write(Buffer.concat([
                Buffer.from([0x05, 0x01, 0x00, 0x03, hostBuf.length]), hostBuf, portBuf,
            ]));
            stage = 'reply';
        }

        socket.on('data', (chunk) => {
            if (done) return;
            buf = Buffer.concat([buf, chunk]);
            try {
                if (stage === 'greet') {
                    if (!need(2)) return;
                    const t = take(2);
                    if (t[0] !== 0x05) return fail(new Error('SOCKS5 版本不符'));
                    if (t[1] === 0x00) { stage = 'request'; return sendRequest(); }
                    if (t[1] === 0x02) {
                        const u = Buffer.from(p.user, 'utf8');
                        const pw = Buffer.from(p.pass, 'utf8');
                        socket.write(Buffer.concat([
                            Buffer.from([0x01, u.length]), u, Buffer.from([pw.length]), pw,
                        ]));
                        stage = 'auth';
                        return;
                    }
                    return fail(new Error('SOCKS5 认证方式不支持'));
                }
                if (stage === 'auth') {
                    if (!need(2)) return;
                    const t = take(2);
                    if (t[1] !== 0x00) return fail(new Error('SOCKS5 账号密码认证失败'));
                    stage = 'request';
                    return sendRequest();
                }
                if (stage === 'reply') {
                    if (!need(4)) return;
                    const rep = buf[1];
                    const atyp = buf[3];
                    let total = 0;
                    if (atyp === 0x01) total = 4 + 4 + 2;
                    else if (atyp === 0x04) total = 4 + 16 + 2;
                    else if (atyp === 0x03) {
                        if (!need(5)) return;
                        total = 5 + buf[4] + 2;
                    } else return fail(new Error('SOCKS5 地址类型不支持'));
                    if (!need(total)) return;
                    take(total);
                    if (rep !== 0x00) return fail(new Error('SOCKS5 连接失败 code=' + rep));
                    return ok();
                }
            } catch (e) {
                fail(e);
            }
        });
    });
}

function proxyTypeOrder() {
    if (CFG.proxyType !== 'auto') return [CFG.proxyType];
    return PROXY_CACHE.type === 'socks5' ? ['socks5', 'http'] : ['http', 'socks5'];
}

// 打开到目标的隧道（同一账号整轮复用同一 IP）
async function openTunnel(targetHost, targetPort, proxyAddr, timeoutMs) {
    let lastErr = null;
    const order = proxyTypeOrder();
    for (let i = 0; i < order.length; i++) {
        const t = order[i];
        try {
            const sock = t === 'socks5'
                ? await openSocks5Tunnel(targetHost, targetPort, proxyAddr, timeoutMs)
                : await openHttpTunnel(targetHost, targetPort, proxyAddr, timeoutMs);
            PROXY_CACHE.type = t;
            return sock;
        } catch (e) {
            lastErr = e;
        }
    }
    throw lastErr || new Error('代理不可用');
}

/* ============================ 底层请求 ============================ */
function connectTarget(host, port, isHttps, proxy, timeoutMs) {
    const openOnce = (proxyAddr) => new Promise((resolve, reject) => {
        const sock = net.connect({ host: host, port: port });
        const timer = setTimeout(() => {
            try { sock.destroy(); } catch (x) { }
            reject(new Error('连接超时'));
        }, timeoutMs);
        sock.once('connect', () => { clearTimeout(timer); resolve(sock); });
        sock.once('error', (e) => { clearTimeout(timer); reject(e); });
    });

    return (async () => {
        let sock = proxy
            ? await openTunnel(host, port, proxy, timeoutMs)
            : await openOnce(null);
        if (!isHttps) return sock;
        return await new Promise((resolve, reject) => {
            const t = tls.connect({ socket: sock, servername: host });
            const timer = setTimeout(() => {
                try { t.destroy(); } catch (x) { }
                reject(new Error('TLS 握手超时'));
            }, timeoutMs);
            t.once('secureConnect', () => { clearTimeout(timer); resolve(t); });
            t.once('error', (e) => { clearTimeout(timer); reject(e); });
        });
    })();
}

async function httpRequest(method, urlStr, bodyStr, headers, proxy, timeoutMs) {
    let u;
    try {
        u = new URL(urlStr);
    } catch (e) {
        return { status: 0, text: '', error: 'URL 不合法：' + urlStr };
    }
    const isHttps = u.protocol === 'https:';
    const host = u.hostname;
    const port = Number(u.port || (isHttps ? 443 : 80));
    const pathPart = (u.pathname || '/') + (u.search || '');
    const hdrs = Object.assign({ Host: u.host }, headers);
    if (bodyStr !== null && bodyStr !== undefined) {
        hdrs['Content-Length'] = Buffer.byteLength(bodyStr);
    }

    let sock;
    try {
        sock = await connectTarget(host, port, isHttps, proxy, timeoutMs);
    } catch (e) {
        return { status: 0, text: '', error: '网络异常：' + (e && e.message ? e.message : e) };
    }

    return await new Promise((resolve) => {
        let settled = false;
        const finish = (r) => {
            if (settled) return;
            settled = true;
            try { agent.destroy(); } catch (e) { }
            try { sock.destroy(); } catch (e) { }
            resolve(r);
        };

        const AgentCls = isHttps ? https.Agent : http.Agent;
        const agent = new AgentCls({ keepAlive: false });
        agent.createConnection = () => sock;

        const req = (isHttps ? https : http).request({
            host: host, port: port, path: pathPart, method: method,
            headers: hdrs, agent: agent,
        }, (res) => {
            const chunks = [];
            res.on('data', (c) => chunks.push(c));
            res.on('end', () => {
                let raw = Buffer.concat(chunks);
                const enc = String(res.headers['content-encoding'] || '').toLowerCase();
                try {
                    if (enc.indexOf('gzip') >= 0) raw = zlib.gunzipSync(raw);
                    else if (enc.indexOf('deflate') >= 0) raw = zlib.inflateSync(raw);
                    else if (raw.length > 2 && raw[0] === 0x1f && raw[1] === 0x8b) raw = zlib.gunzipSync(raw);
                } catch (e) { }
                finish({ status: res.statusCode, text: raw.toString('utf8'), headers: res.headers });
            });
            res.on('error', (e) => finish({ status: 0, text: '', error: '网络异常：' + (e && e.message ? e.message : e) }));
        });

        const timer = setTimeout(() => {
            try { req.destroy(new Error('TIMEOUT')); } catch (e) { }
        }, timeoutMs);
        req.on('close', () => clearTimeout(timer));
        req.on('error', (e) => {
            clearTimeout(timer);
            finish({ status: 0, text: '', error: '网络异常：' + (e && e.message ? e.message : e) });
        });

        if (bodyStr !== null && bodyStr !== undefined) req.write(bodyStr);
        req.end();
    });
}

/* ============================ 请求封装（JSON 形态，与 App 抓包一致） ============================ */
async function request(method, apiPath, body, opt) {
    const o = opt || {};
    const urlStr = apiPath.indexOf('http') === 0 ? apiPath : BASE + apiPath;
    const headers = {
        'Accept': 'application/json',
        'Content-Type': 'application/json',
        'Appversion': APP_VER,
        'Deviceid': o.deviceId || '',
        'Accept-Language': 'zh-CN',
        'User-Agent': UA,
        'Cache-Control': 'no-cache',
    };
    if (o.token) headers['Authorization'] = 'Bearer ' + o.token;

    const bodyStr = (body === null || body === undefined) ? null : JSON.stringify(body);
    const res = await httpRequest(String(method).toUpperCase(), urlStr, bodyStr, headers,
        o.proxy || null, o.timeoutMs || TIMEOUT);

    let json = null;
    try { json = JSON.parse(res.text); } catch (e) { json = null; }
    let code = null;
    let msg = '';
    if (json && typeof json === 'object' && !Array.isArray(json)) {
        code = (json.code === undefined ? null : json.code);
        msg = String(json.msg || json.message || '');
    }
    return {
        http: res.status,
        json: json,
        code: code,
        msg: msg,
        ok: res.status === 200 && String(code) === '0',
        raw: res.text || '',
        error: res.error || '',
    };
}

/* ============================ 代理提取 ============================ */
async function fetchProxy(idx) {
    const api = CFG.proxyApi;
    if (!api) return null;

    for (let i = 1; i <= PROXY_MAX_TRY; i++) {
        let text = '';
        try {
            const r = await httpRequest('GET', api, null,
                { 'Accept': '*/*', 'User-Agent': UA }, null, 15000);
            text = r.text || '';
            if (!r.status || r.status >= 400) throw new Error('接口 HTTP ' + (r.status || r.error));
        } catch (e) {
            log('提取 IP 第 ' + i + '/' + PROXY_MAX_TRY + ' 次失败：' + (e && e.message ? e.message : e), idx);
            if (i < PROXY_MAX_TRY) await sleep(1000);
            continue;
        }

        const m = text.match(/([0-9A-Za-z_.\-]+(?::[^@\s\/]+)?@)?(\d{1,3}(?:\.\d{1,3}){3})\s*[:：]\s*(\d{2,5})/);
        const addr = m ? m[2] + ':' + m[3] : '';
        if (!addr) {
            log('提取 IP 第 ' + i + '/' + PROXY_MAX_TRY + ' 次失败：返回里没找到 ip:port', idx);
            if (i < PROXY_MAX_TRY) await sleep(1000);
            continue;
        }

        // 探活：用本家只读接口过一遍代理，坏节点直接淘汰
        const probe = await request('GET', '/app/version?platform=android', null,
            { deviceId: '', proxy: addr, timeoutMs: 15000 });
        if (probe.http && probe.http < 500) {
            log('本号绑定代理 ' + addr + '（第 ' + i + ' 次提取，整轮不换）', idx);
            return addr;
        }
        log('提取 IP 第 ' + i + '/' + PROXY_MAX_TRY + ' 次探测失败：' + msgOf(probe), idx);
        if (i < PROXY_MAX_TRY) await sleep(1000);
    }

    log('连续 ' + PROXY_MAX_TRY + ' 次提取 IP 失败 → 本号跳过运行', idx);
    return null;
}

/* ============================ 协议：登录 ============================ */
async function login(account, password, deviceId, proxy, idx) {
    const r = await request('POST', '/auth/login',
        { account: String(account), password: String(password) },
        { deviceId: deviceId, proxy: proxy });

    if (!r.json) {
        log('登录失败：HTTP ' + r.http + ' ' + msgOf(r), idx);
        return null;
    }
    if (codeOf(r) !== '0') {
        log('登录失败：code=' + codeOf(r) + ' ' + msgOf(r), idx);
        return null;
    }
    const d = dataOf(r);
    const tk = d.token || {};
    const user = d.user || {};
    if (!tk.access_token) {
        log('登录返回里没有 access_token', idx);
        return null;
    }
    return {
        account: account,
        token: tk.access_token,
        refresh: tk.refresh_token || '',
        userSn: (user.user_sn === undefined ? null : user.user_sn),
        nickname: user.nickname || '',
        verified: !!user.verified,
        deviceId: deviceId,
        proxy: proxy || '',
        suanli: user.suanli,
        xq: user.xq_coin,
    };
}

async function refreshToken(sess) {
    if (!sess.refresh) return false;
    const r = await request('POST', '/auth/refresh', { refresh_token: sess.refresh },
        { deviceId: sess.deviceId, proxy: sess.proxy });
    if (codeOf(r) !== '0') return false;
    const tk = dataOf(r).token || {};
    if (!tk.access_token) return false;
    sess.token = tk.access_token;
    if (tk.refresh_token) sess.refresh = tk.refresh_token;
    return true;
}

async function getMe(sess) {
    const r = await request('GET', '/auth/me', null,
        { token: sess.token, deviceId: sess.deviceId, proxy: sess.proxy });
    if (codeOf(r) === '0') {
        const user = dataOf(r).user || {};
        if (user.user_sn !== undefined && user.user_sn !== null) sess.userSn = user.user_sn;
        sess.nickname = user.nickname || sess.nickname || '';
        sess.verified = !!user.verified;
        sess.suanli = user.suanli;
        sess.xq = user.xq_coin;
        return { ok: true, res: r, user: user };
    }
    return { ok: false, res: r, user: {} };
}

async function ensureLogin(sess, idx) {
    let me = await getMe(sess);
    if (me.ok) return true;
    if (me.res.http === 401) {
        if (await refreshToken(sess)) {
            me = await getMe(sess);
            if (me.ok) return true;
        }
    }
    log('登录态校验失败：HTTP ' + me.res.http + ' code=' + codeOf(me.res) + ' ' + msgOf(me.res), idx);
    return false;
}

/* ============================ 协议：业务 ============================ */
// 单次广告奖励上报（Turbo/AnyThink 客户端自请求接口）
async function adReport(sess, channel) {
    const body = {
        user_custom_data: DAILY_TASK,
        network_id: channel,
        device_id: '',
        user_id: String(sess.userSn === undefined || sess.userSn === null ? '' : sess.userSn),
        anythink_reward_fallback: 1,
    };
    return await request('POST', AWARD_URL, body,
        { deviceId: sess.deviceId, proxy: sess.proxy });
}

// 收取 XQ（内部判断：已收则跳过；未实名则提示）
async function claimXq(sess, idx) {
    const r = await request('GET', '/suanli', null,
        { token: sess.token, deviceId: sess.deviceId, proxy: sess.proxy });
    if (codeOf(r) !== '0') {
        log('查询算力失败：' + (msgOf(r) || ('code=' + codeOf(r))), idx);
        return false;
    }
    const today = dataOf(r).today || {};
    if (today.claimed) {
        log('XQ 今日已收取，跳过', idx);
        return true;
    }

    const cr = await request('POST', '/suanli/claim', {},
        { token: sess.token, deviceId: sess.deviceId, proxy: sess.proxy });
    const code = codeOf(cr);
    if (code === '0') {
        const rd = dataOf(cr);
        sess.xq = rd.balance;
        log('收取成功 +' + num(rd.amount, 4) + ' XQ · 余额 ' + num(rd.balance, 4), idx);
        return true;
    }
    if (code === '40056') {
        log('收取失败：请先完成实名认证（App 内 我的 -> 实名认证）', idx);
        return false;
    }
    if (code === '42904') {
        log('今日已收取，无需重复', idx);
        return true;
    }
    log('收取失败：code=' + code + ' ' + msgOf(cr), idx);
    return false;
}

// 每日任务：刷满看广告次数 -> 看完后收 XQ
async function taskDaily(sess, idx) {
    const r = await request('GET', '/daily-tasks', null,
        { token: sess.token, deviceId: sess.deviceId, proxy: sess.proxy });
    if (codeOf(r) !== '0') {
        log('查询每日任务失败：' + (msgOf(r) || ('code=' + codeOf(r))), idx);
        return false;
    }
    const d = dataOf(r);
    const done = parseInt(d.done, 10) || 0;
    const total = parseInt(d.total, 10) || 0;
    const canWatch = !!d.can_watch;
    log('每日任务进度 ' + done + '/' + total, idx);

    if (sess.userSn === null || sess.userSn === undefined || sess.userSn === '') {
        log('缺少 user_sn，无法上报', idx);
        return false;
    }

    if (done >= total) {
        log('今日广告已看完（' + done + '/' + total + '），检查 XQ...', idx);
        await claimXq(sess, idx);
        return true;
    }
    if (!canWatch) {
        log('服务端标记今日不可再看，跳过', idx);
        return true;
    }

    const left = total - done;
    let success = 0;
    for (let i = 0; i < left; i++) {
        const n = done + i + 1;
        let ch = randomChannel();
        let rr = await adReport(sess, ch);
        if (rr.http !== 200) {
            await sleep(1500);
            const ch2 = randomChannel();
            const rr2 = await adReport(sess, ch2);
            if (rr2.http === 200) { rr = rr2; ch = ch2; }
        }
        if (rr.http === 200) {
            success++;
            log('看广告上报 ' + n + '/' + total + '（渠道 ' + ch + '）-> +0.5 算力', idx);
        } else {
            log('看广告上报 ' + n + ' 失败：HTTP ' + rr.http + ' ' + msgOf(rr), idx);
        }
        if (i < left - 1) {
            const wait = randomDelaySec();
            log('等待 ' + wait + ' 秒（模拟观看节奏）', idx);
            await sleep(wait * 1000);
        }
    }

    const r2 = await request('GET', '/daily-tasks', null,
        { token: sess.token, deviceId: sess.deviceId, proxy: sess.proxy });
    let watchedAll = false;
    if (codeOf(r2) === '0') {
        const d2 = dataOf(r2);
        const done2 = parseInt(d2.done, 10) || 0;
        const total2 = parseInt(d2.total, 10) || 0;
        log('上报结束，当前进度 ' + done2 + '/' + total2 + '（本次成功 ' + success + ' 次）', idx);
        watchedAll = done2 >= total2;
    }

    if (watchedAll) {
        await claimXq(sess, idx);
    } else {
        log('广告未看完，本次不执行收取 XQ', idx);
    }
    return success > 0 || done >= total;
}

// 领取服务器产出
async function taskServer(sess, idx) {
    const g = await request('GET', '/servers', null,
        { token: sess.token, deviceId: sess.deviceId, proxy: sess.proxy });
    if (codeOf(g) !== '0') {
        log('查询服务器失败：' + (msgOf(g) || ('code=' + codeOf(g))), idx);
        return false;
    }
    const list = dataOf(g).list;
    if (!Array.isArray(list) || list.length === 0) {
        log('当前没有服务器（需先在 App 内质押/购买），跳过', idx);
        return true;
    }
    log('服务器 ' + list.length + ' 台', idx);

    const r = await request('POST', '/servers/claim', {},
        { token: sess.token, deviceId: sess.deviceId, proxy: sess.proxy });
    if (codeOf(r) === '0') {
        const rd = dataOf(r);
        const rows = parseInt(rd.paid_rows, 10) || 0;
        if (rows > 0) {
            log('领取服务器产出成功：入账 ' + num(rd.balance, 2) + ' 算力（' + rows + ' 条）', idx);
        } else {
            log('暂无可收取的产出（' + (msgOf(r) || '') + '）', idx);
        }
        return true;
    }
    log('领取服务器产出失败：code=' + codeOf(r) + ' ' + msgOf(r), idx);
    return false;
}

// 查询资产
async function taskAssets(sess, idx) {
    const me = await getMe(sess);
    if (!me.ok) {
        log('查询资产失败：' + (msgOf(me.res) || ('code=' + codeOf(me.res))), idx);
        return false;
    }
    const user = me.user;

    let today = {};
    const s = await request('GET', '/suanli', null,
        { token: sess.token, deviceId: sess.deviceId, proxy: sess.proxy });
    if (codeOf(s) === '0') today = dataOf(s).today || {};

    let coin = null;
    const c = await request('GET', '/coins', null,
        { token: sess.token, deviceId: sess.deviceId, proxy: sess.proxy });
    if (codeOf(c) === '0') {
        const acc = dataOf(c).account || {};
        coin = acc.coin;
    }

    log('账号 ' + mask(sess.account || user.mobile) + ' · ' + (user.nickname || '-') +
        ' · uid ' + (user.id === undefined ? '-' : user.id), idx);
    log('算力 ' + num(user.suanli, 2) + ' · XQ ' + num(user.xq_coin, 4) + ' · 金币 ' + num(coin, 2), idx);
    log('实名 ' + (user.verified ? '已实名' : '未实名') +
        ' · 今日可收 ' + num(today.amount, 4) + ' XQ' +
        ' · 已收 ' + (today.claimed ? '是' : '否'), idx);
    return true;
}

const TASK_MAP = {
    daily: taskDaily,
    server: taskServer,
    assets: taskAssets,
};

/* ============================ 单账号执行 ============================ */
async function runAccount(item, idx, totalCnt) {
    const tag = totalCnt > 1 ? (idx + '/' + totalCnt) : '';
    const deviceId = buildDeviceId(item.account);
    let proxy = null;

    if (CFG.proxyApi) {
        proxy = await fetchProxy(tag);
        if (!proxy) return false;
    }

    try {
        const sess = await login(item.account, item.password, deviceId, proxy, tag);
        if (!sess) return false;

        if (!(await ensureLogin(sess, tag))) return false;
        log('登录态就绪：' + mask(item.account), tag);

        const fn = TASK_MAP[CFG.task] || taskDaily;
        return !!(await fn(sess, tag));
    } catch (e) {
        log('执行异常：' + (e && e.message ? e.message : e), tag);
        return false;
    }
}

/* ============================ 并发 ============================ */
async function runWithLimit(items, limit, worker) {
    const total = items.length;
    const results = new Array(total);
    let cursor = 0;

    async function lane() {
        while (true) {
            const i = cursor++;
            if (i >= total) return;
            try {
                results[i] = !!(await worker(items[i], i + 1, total));
            } catch (e) {
                log('账号异常：' + (e && e.message ? e.message : e), i + 1);
                results[i] = false;
            }
        }
    }

    const lanes = [];
    const n = Math.max(1, Math.min(limit, total));
    for (let k = 0; k < n; k++) lanes.push(lane());
    await Promise.all(lanes);
    return results;
}

/* ============================ 通知 ============================ */
async function notify(title, content) {
    try {
        const sendNotify = require('./sendNotify');
        if (typeof sendNotify === 'function') { await sendNotify(title, content); return true; }
        const fn = sendNotify && (sendNotify.sendNotify || sendNotify.default);
        if (typeof fn === 'function') { await fn(title, content); return true; }
    } catch (e) { }
    return false;
}

/* ============================ 入口 ============================ */
(async () => {
    const started = Date.now();
    const accounts = parseAccounts(CFG.accountsRaw);
    const taskName = { daily: '每日任务', server: '领取服务器', assets: '查询资产' }[CFG.task] || CFG.task;

    if (accounts.length === 0) {
        log('未配置账号：请在青龙「环境变量」里添加 AIW（格式 手机号----密码），');
        log('或直接打开本脚本，在最上方 AIW_ACCOUNTS_RAW 那一行填写。');
        return;
    }

    log('AI世界青龙脚本启动 · 任务【' + taskName + '】· 账号 ' + accounts.length +
        ' 个 · 并发 ' + CFG.concurrency + ' · 间隔 ' + CFG.delayMin + '~' + CFG.delayMax + 's' +
        ' · 渠道 ' + CFG.channels.join(','));
    if (CFG.proxyApi) log('代理接口已启用（单号单 IP，整轮不换）');
    else log('未配置代理，直连运行');

    const results = await runWithLimit(accounts, CFG.concurrency, runAccount);

    let okCnt = 0;
    for (let i = 0; i < results.length; i++) if (results[i]) okCnt++;
    const failCnt = results.length - okCnt;
    const cost = (Date.now() - started) / 1000;

    log('本轮结束 · 成功 ' + okCnt + ' · 失败 ' + failCnt + ' · 耗时 ' + cost.toFixed(1) + ' 秒');

    const tail = LOG_BUFFER.slice(-20).join('\n');
    await notify('AI世界 [' + taskName + ']',
        '成功 ' + okCnt + ' / 共 ' + results.length + '，耗时 ' + cost.toFixed(0) + ' 秒\n' + tail);
})().catch((e) => {
    log('脚本异常：' + (e && e.stack ? e.stack : e));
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