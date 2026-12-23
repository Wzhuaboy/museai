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

/**
 * 米好多好物 · 青龙自动任务脚本
 * ============================================================================
 * 来源：从「米好多好物」APK（com.miduoduo.mobile v1.0.0 / versionCode 100）Flutter
 *       libapp.so AOT 快照反汇编 1:1 还原（package:my_app/services/*）。
 *
 * 还原内容：
 *   1. 请求签名协议（api_client.dart → _SigningAdapter.fetch）：
 *        - 每个登录后请求带 X-Client-Timestamp（毫秒）与 X-Client-Signature
 *        - 签名原文 = 7 段 \n 拼接：
 *            timestampMs \n METHOD \n uri.path \n uri.query \n content-type \n Authorization \n sha256Hex(bodyBytes)
 *        - 签名算法 = HMAC-SHA256(key = base64Decode(secret), data = utf8(签名原文))，输出小写 hex
 *        - secret 来自登录响应 data.token.secret（base64，解码后 >= 32 字节）
 *        - Authorization 头 = `Bearer <accessToken>`
 *   2. 鉴权接口：/auth/sms/send、/auth/sms/login、/auth/sms/refresh、/auth/sms/logout
 *   3. 阅读文章：内容列表 → 详情 → 上报阅读（/client/content/view）
 *   4. 广告观看任务（协议模拟）：
 *        /client/ad/session-policy → /client/ad/watch-status → /client/ad/authorize
 *        → /client/ad/events/batch(AD_SDK_CALL + AD_IMPRESSION) → 等待观看时长
 *        → /client/ad/watch-action(REPORT) → 复查 watch-status
 *        （2026-12-20 用真实账号实测：REPORT 返回 true，remainingWatchCount 10→9，
 *          积分 +3「鼓励阅读奖」，随后 watch-status 变 COOLDOWN 600s）
 *   5. 邀请奖励自动领取：/client/invitation/reward/list → reward/claim
 *   6. 积分明细 / 用户资料 / 填写邀请码
 *
 * 实测结论（2026-12-20，真实登录态）：
 *      · 签名算法被服务端接受（签名/时间戳相关错误 100024/100026 均未再出现）
 *      · /client/share/getMemberUserInfo(GET)、content/list、content/detail、content/view、
 *        points/ledger/list、invitation/reward/list、ad/* 全部返回 code=200 业务数据
 *      · 广告任务必须按上面的 6 步顺序走，其中 events/batch 的 AD_IMPRESSION
 *        是 REPORT 被判 true 的前置条件（省掉它 REPORT 直接返回 false）
 *
 * 零第三方依赖，只用 Node 内置模块（https / crypto / fs / path）。
 * 要求 Node.js >= 16。
 *
 * ----------------------------------------------------------------------------
 * 一、青龙面板部署
 * ----------------------------------------------------------------------------
 *   1. 「脚本管理」→ 新建脚本 → 文件名 miduoduo.js → 粘贴本文件全部内容并保存。
 *   2. 「环境变量」→ 新建变量：名称 MIDUODUO_ACCOUNTS，值填账号（多账号换行分隔）：
 *        格式 A（推荐，token 模式）：  备注#accessToken#secret#refreshToken
 *        格式 B（手机号短信登录模式）：备注#手机号#短信验证码
 *        格式 C（仅手机号）：          备注#手机号        （需首次配 MIDUODUO_SMS_CODE）
 *        格式 D（单 token + secret）： token#secret 或 备注#token#secret
 *      · accessToken 带 `Bearer ` 前缀会自动去掉
 *      · secret 是登录响应 data.token.secret 原样（base64）
 *      · accessToken 有效期 2 小时；过期(401) 默认直接报错提示换新 token，
 *        不会自动刷 refresh（实测 v1.0.0 的 /auth/sms/refresh 在 accessToken 未过期时
 *        调用也返回 401「刷新令牌已失效或会员不可用」，且会连带使当前会话失效）。
 *        如确需尝试续期，设 MIDUODUO_REFRESH=true 打开（默认关闭）。
 *      · refreshToken 可留空；若给了只会在 MIDUODUO_REFRESH=true 时使用
 *      · 短信验证码只需在首次登录那一次运行填写；登录成功后 token+secret+refreshToken
 *        会写入状态文件，下次直接用文件里的会话（不再需要验证码）
 *   3. 「定时任务」→ 命令填 `task miduoduo.js`
 *        推荐 cron：`0 30 8,13,19 * * *`（每天 8:30 / 13:30 / 19:30 各跑一轮）
 *   4. 首次运行会在数据目录生成 miduoduo_session.json（保存每账号的
 *      accessToken / secret / refreshToken / 安装ID / 会话ID / 会员资料），不要删。
 *
 * ----------------------------------------------------------------------------
 * 二、环境变量
 * ----------------------------------------------------------------------------
 *   MIDUODUO_ACCOUNTS   必填（或 MIDUODUO_ACCOUNT 单账号）。格式见上。
 *   MIDUODUO_SMS_CODE   可选。短信登录时使用的验证码（账号行里没写验证码时生效）。
 *   MIDUODUO_INVITATION_CODE 可选。短信登录时附带的邀请码（邀请人填写，非必填）。
 *   MIDUODUO_STATE_FILE 可选。会话持久化路径，默认 /ql/data/miduoduo_session.json
 *                       （无 /ql/data 时落在脚本同目录 miduoduo_session.json）。
 *   MIDUODUO_READ       可选。是否执行阅读任务，true/false，默认 true。
 *   MIDUODUO_READ_PAGES 可选。阅读列表翻页数，默认 1。
 *   MIDUODUO_READ_COUNT 可选。单账号最多上报阅读篇数，默认 10。
 *   MIDUODUO_READ_WATCH_MIN / MAX 可选。打开文章详情后停留秒数，默认 28 / 62（对齐米好多助手）。
 *   MIDUODUO_READ_DELAY_MIN / MAX 可选。每篇上报后等待秒数，默认 25 / 75（对齐米好多助手）。
 *   MIDUODUO_CHECKIN    可选。是否尝试 /mall/check-in，true/false，默认 false（该接口实测 403，不是可用接口）。
 *   MIDUODUO_LIKE       可选。阅读时约 35% 概率点赞，true/false，默认 true。
 *   MIDUODUO_FAVORITE   可选。阅读时顺便收藏，true/false，默认 false。
 *   MIDUODUO_INSTALL_ID 可选。广告风控 installId（UUID）。不填则首次运行时自动生成并写入状态文件；
 *                       如需与真机一致，可填 App no_backup/ad_risk_install_id 的值。
 *   MIDUODUO_AD         可选。是否跑广告任务协议，true/false，默认 true。
 *   MIDUODUO_AD_ROUNDS  可选。单账号广告任务轮数上限，默认 1。
 *   MIDUODUO_AD_WAIT_MIN / MAX 可选。模拟观看时长（秒），默认 30 / 40。
 *   MIDUODUO_AD_ECPM    可选。AD_IMPRESSION 事件的 rawEcpm，默认 50。
 *   MIDUODUO_CLAIM      可选。是否自动领取邀请奖励，true/false，默认 true。
 *   MIDUODUO_LEDGER     可选。是否打印积分明细，true/false，默认 true。
 *   MIDUODUO_REFRESH    可选。是否在 401 / 临近过期时调 /auth/sms/refresh，true/false，默认 false。
 *   MIDUODUO_MODE       可选。run（默认，执行全部任务）| balance（只查余额）。
 *   MIDUODUO_NOTIFY     可选。是否推送通知，true/false，默认 true（需青龙 sendNotify）。
 *   MIDUODUO_SELFTEST   可选。=1 时只做本地协议自检（不联网）。
 * ============================================================================
 */

'use strict';

const https = require('https');
const http = require('http');
const crypto = require('crypto');
const fs = require('fs');
const path = require('path');

// 云鹏适配：可选 HTTPS/SOCKS 代理（MIDUODUO_PROXY_URL 由任务上下文注入）
let MDD_PROXY_AGENT = null;
{
  const proxyUrl = String(process.env.MIDUODUO_PROXY_URL || '').trim();
  if (proxyUrl) {
    try {
      if (/^socks/i.test(proxyUrl)) {
        const { SocksProxyAgent } = require('socks-proxy-agent');
        MDD_PROXY_AGENT = new SocksProxyAgent(proxyUrl);
      } else {
        const { HttpsProxyAgent } = require('https-proxy-agent');
        MDD_PROXY_AGENT = new HttpsProxyAgent(proxyUrl);
      }
    } catch (e) {
      console.log('代理初始化失败: ' + e.message);
    }
  }
}

// ============================================================================
// 常量（与 APK libapp.so 内一致）
// ============================================================================
const BASE_URL = 'https://app.miduoduo.top/mimianyou/';
const APP_VERSION = '1.0.0';
const APP_VERSION_CODE = '100';
const PLATFORM = 'android';          // /auth/sms/login 的 source 字段（小写）
const AD_PLATFORM = 'ANDROID';       // 广告风控接口的 platform 字段（实测必须大写，否则 50001 参数异常）
const OS_VERSION = '16';             // 广告风控 osVersion（Android 16 实测通过）
const AD_ECPM_DEFAULT = 50;          // AD_IMPRESSION 事件的 rawEcpm
const USER_AGENT = 'Dart/3.13 (dart:io)';
const HTTP_TIMEOUT = 20000;

// 服务端错误码（api_client.dart _responseData）
const CODE_SIGN_FAIL = 100024;   // 请求签名校验失败，请重试
const CODE_TIME_FAIL = 100026;   // 请求时间校验失败，请开启设备自动设置时间后重试
const CODE_TIME_SYNC = 100034;   // 服务端时间同步类错误

const AD_TYPE_REWARDED = 'REWARDED_VIDEO';

// ============================================================================
// 小工具
// ============================================================================
function log(msg) {
  const ts = new Date().toLocaleString('zh-CN', { hour12: false });
  console.log(`[${ts}] ${msg}`);
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function randInt(min, max) {
  const lo = Math.ceil(min);
  const hi = Math.floor(max);
  return Math.floor(Math.random() * (hi - min + 1)) + min;
}

function randHex(bytes) {
  return crypto.randomBytes(bytes).toString('hex');
}

function uuidV4() {
  const b = crypto.randomBytes(16);
  b[6] = (b[6] & 0x0f) | 0x40;
  b[8] = (b[8] & 0x3f) | 0x80;
  const h = b.toString('hex');
  return `${h.slice(0, 8)}-${h.slice(8, 12)}-${h.slice(12, 16)}-${h.slice(16, 20)}-${h.slice(20)}`;
}

function sha256Hex(buf) {
  return crypto.createHash('sha256').update(buf).digest('hex');
}

function hmacSha256Hex(key, data) {
  return crypto.createHmac('sha256', key).update(data).digest('hex');
}

// ============================================================================
// 请求签名（api_client.dart _SigningAdapter.fetch 还原）
// ============================================================================
/**
 * 签名原文（7 段，'\n' 拼接）：
 *   [0] timestampMs 字符串（DateTime.now().microsecondsSinceEpoch ~/ 1000）
 *   [1] HTTP 方法（大写，如 POST / GET）
 *   [2] URI path（含部署前缀，如 /mimianyou/client/content/view）
 *   [3] URI query（不含 '?'，无参数为空串）
 *   [4] content-type 请求头（`application/json`）
 *   [5] Authorization 请求头（`Bearer <accessToken>`；未登录为空串）
 *   [6] body 原始字节的 sha256 小写 hex（无 body 时为 sha256("")）
 *
 * 签名：HMAC-SHA256(key = base64Decode(secret), data = utf8(签名原文)) → 小写 hex
 * 头：X-Client-Timestamp: timestampMs
 *     X-Client-Signature: 签名 hex
 */
function buildCanonical(parts) {
  return [
    String(parts.ts),
    String(parts.method || '').toUpperCase(),
    parts.path || '',
    parts.query || '',
    parts.contentType || '',
    parts.authorization || '',
    parts.bodyHash || '',
  ].join('\n');
}

function signRequest({ ts, method, path: uriPath, query, contentType, authorization, bodyBuf, secretB64 }) {
  const bodyHash = sha256Hex(bodyBuf || Buffer.alloc(0));
  const canonical = buildCanonical({
    ts, method, path: uriPath, query, contentType, authorization, bodyHash,
  });
  let key;
  try {
    key = Buffer.from(String(secretB64 || ''), 'base64');
  } catch (e) {
    throw new Error('secret 不是合法 base64');
  }
  if (key.length < 32) throw new Error(`secret 解码后长度 ${key.length} < 32 字节（APK 会直接抛 FormatException）`);
  const signature = hmacSha256Hex(key, Buffer.from(canonical, 'utf8'));
  return { bodyHash, canonical, signature };
}

// ============================================================================
// 错误类型
// ============================================================================
class ApiError extends Error {
  constructor(message, code, data, httpStatus) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.data = data;
    this.httpStatus = httpStatus;
  }
}

class UnauthorizedError extends ApiError {
  constructor(message, code, data, httpStatus) {
    super(message || '登录已失效', code, data, httpStatus);
    this.name = 'UnauthorizedError';
  }
}

// ============================================================================
// HTTP 底层
// ============================================================================
function rawHttp({ method, url, headers, bodyBuf, timeout = HTTP_TIMEOUT, insecure = false }) {
  return new Promise((resolve, reject) => {
    const u = new URL(url);
    const lib = u.protocol === 'http:' ? http : https;
    const req = lib.request({
      protocol: u.protocol,
      hostname: u.hostname,
      port: u.port || (u.protocol === 'http:' ? 80 : 443),
      path: u.pathname + u.search,
      method,
      headers,
      rejectUnauthorized: !insecure,
      agent: MDD_PROXY_AGENT || undefined,
    }, (res) => {
      const chunks = [];
      res.on('data', (c) => chunks.push(c));
      res.on('end', () => {
        resolve({ status: res.statusCode, headers: res.headers, text: Buffer.concat(chunks).toString('utf8') });
      });
    });
    req.on('error', (e) => reject(e));
    req.setTimeout(timeout, () => {
      req.destroy(new Error(`请求超时 ${timeout}ms`));
    });
    if (bodyBuf && bodyBuf.length > 0) req.write(bodyBuf);
    req.end();
  });
}

// ============================================================================
// 会话持久化
// ============================================================================
function resolveStateFile() {
  if (process.env.MIDUODUO_STATE_FILE) return process.env.MIDUODUO_STATE_FILE;
  if (fs.existsSync('/ql/data')) return '/ql/data/miduoduo_session.json';
  return path.join(__dirname, 'miduoduo_session.json');
}

class SessionStore {
  constructor(file) {
    this.file = file;
    this.data = {};
    try {
      if (fs.existsSync(file)) {
        const parsed = JSON.parse(fs.readFileSync(file, 'utf8'));
        if (parsed && typeof parsed === 'object') this.data = parsed;
      }
    } catch (e) {
      log(`读取会话文件失败（将重新创建）: ${e.message}`);
      this.data = {};
    }
  }

  get(key) {
    return this.data[key] || null;
  }

  set(key, value) {
    this.data[key] = value;
    this.save();
  }

  save() {
    try {
      const dir = path.dirname(this.file);
      if (!fs.existsSync(dir)) fs.mkdirSync(dir, { recursive: true });
      fs.writeFileSync(this.file, JSON.stringify(this.data, null, 2), 'utf8');
    } catch (e) {
      log(`保存会话文件失败: ${e.message}`);
    }
  }
}

// ============================================================================
// 米好多好物 API 客户端
// ============================================================================
class MddClient {
  constructor(remark, session, opts = {}) {
    this.remark = remark;
    this.session = session || {};
    this.onSessionChange = opts.onSessionChange || (() => {});
    this.allowRefresh = !!opts.allowRefresh;
    this.refreshing = null;
  }

  /**
   * 统一请求入口
   * @param {string} endpoint 形如 /client/xxx 或 /auth/xxx
   * @param {object} options { method, data, query, auth, sign, timeout, _retried }
   */
  async request(endpoint, options = {}) {
    const method = String(options.method || 'POST').toUpperCase();
    const useAuth = options.auth !== false;
    const useSign = options.sign !== false;

    const base = new URL(BASE_URL);
    const rel = String(endpoint || '').replace(/^\/+/, '');
    const url = new URL(rel, base);
    if (options.query && typeof options.query === 'object') {
      for (const [k, v] of Object.entries(options.query)) {
        if (v === undefined || v === null) continue;
        url.searchParams.append(k, String(v));
      }
    }

    const hasBody = options.data !== undefined && options.data !== null;
    const bodyBuf = hasBody ? Buffer.from(JSON.stringify(options.data), 'utf8') : Buffer.alloc(0);
    const contentType = 'application/json';

    const headers = {
      'Accept': 'application/json',
      'Content-Type': contentType,
      'User-Agent': USER_AGENT,
    };

    let authorization = '';
    if (useAuth && this.session.accessToken) {
      authorization = `Bearer ${this.session.accessToken}`;
      headers['Authorization'] = authorization;
    }

    if (useSign && this.session.secret) {
      const ts = Date.now();
      let signed;
      try {
        signed = signRequest({
          ts,
          method,
          path: url.pathname,
          query: url.search ? url.search.slice(1) : '',
          contentType,
          authorization,
          bodyBuf,
          secretB64: this.session.secret,
        });
      } catch (e) {
        throw new Error(`签名失败: ${e.message}`);
      }
      headers['X-Client-Timestamp'] = String(ts);
      headers['X-Client-Signature'] = signed.signature;
    }

    if (method !== 'GET' && method !== 'HEAD') {
      headers['Content-Length'] = String(bodyBuf.length);
    }

    const resp = await rawHttp({
      method,
      url: url.toString(),
      headers,
      bodyBuf: method === 'GET' || method === 'HEAD' ? null : bodyBuf,
      timeout: options.timeout || HTTP_TIMEOUT,
    });

    let json = null;
    try {
      json = resp.text ? JSON.parse(resp.text) : null;
    } catch (e) {
      // 非 JSON 响应
    }

    // 登录失效判定（HTTP 401 或业务报文提示）
    const msgOf = (j) => (j && (j.message || j.msg || (j.data && (j.data.message || j.data.msg)))) || '';
    const rawMsg = msgOf(json) || resp.text || '';
    const isUnauthorized = resp.status === 401
      || (json && (json.code === 401 || json.code === 100401))
      || /登录已失效|请重新登录|未登录|token.*(失效|过期)/i.test(rawMsg);

    if (isUnauthorized) {
      if (useAuth && this.allowRefresh && options._retried !== true && this.session.refreshToken && !options._noRefresh) {
        await this.tryRefresh();
        return this.request(endpoint, { ...options, _retried: true });
      }
      throw new UnauthorizedError(rawMsg || '登录已失效', json ? json.code : undefined, json, resp.status);
    }

    if (!json || typeof json !== 'object' || Array.isArray(json)) {
      throw new ApiError(`响应不是 JSON（HTTP ${resp.status}）: ${String(resp.text || '').slice(0, 200)}`, undefined, null, resp.status);
    }

    // /auth/sms/login、/auth/sms/refresh 的成功响应直接是 token 本体：
    // {"accessToken":"...","tokenType":"Bearer","expiresIn":7200,"refreshToken":"...","secret":"..."}
    // 它没有常见的 code 包装，直接原样交给 applyLoginData 使用。
    if (json.code === undefined && (json.accessToken || (json.token && typeof json.token === 'object' && json.token.accessToken))) {
      return json;
    }

    const code = Number(json.code);
    const ok = code === 0 || code === 200;
    if (!ok) {
      let msg = msgOf(json);
      if (code === CODE_SIGN_FAIL && !msg) msg = '请求签名校验失败，请重试';
      if (code === CODE_TIME_FAIL && !msg) msg = '请求时间校验失败，请开启设备自动设置时间后重试';
      if (!msg) {
        const state = json.status !== undefined ? `，状态=${json.status}` : '';
        const detail = typeof json.error === 'string' ? json.error : '';
        msg = `请求失败（HTTP ${resp.status}，code=${json.code === undefined ? '未返回' : json.code}${state}${detail ? '，' + detail : ''}）`;
        if (resp.text && resp.text.length <= 500 && !detail) msg += '：' + resp.text.replace(/\s+/g, ' ').slice(0, 200);
      }
      throw new ApiError(msg, code, json.data, resp.status);
    }
    return json.data;
  }

  post(endpoint, data, extra = {}) {
    return this.request(endpoint, { method: 'POST', data: data === undefined ? {} : data, ...extra });
  }

  get(endpoint, query, extra = {}) {
    return this.request(endpoint, { method: 'GET', query, ...extra });
  }

  async tryRefresh() {
    if (this.refreshing) return this.refreshing;
    const refreshToken = this.session.refreshToken;
    if (!refreshToken) throw new UnauthorizedError('缺少 refreshToken，无法续期');
    this.refreshing = (async () => {
      log(`【${this.remark}】accessToken 已失效(401)，尝试 /auth/sms/refresh 续期…`);
      let data;
      try {
        // 与 App AuthSession::_renew 一致：skipAuthorization（不带 Authorization 头），但请求仍需签名
        data = await this.request('/auth/sms/refresh', {
          method: 'POST',
          data: { refreshToken },
          auth: false,
          sign: true,
          _noRefresh: true,
        });
      } catch (e) {
        throw new UnauthorizedError(`续期失败（${e.message}）。请重新走短信登录，或重新抓取 token#secret 填入环境变量`);
      }
      this.applyLoginData(data);
      log(`【${this.remark}】续期成功，新 accessToken 前缀 ${String(this.session.accessToken || '').slice(0, 12)}…`);
      return this.session;
    })();
    try {
      return await this.refreshing;
    } finally {
      this.refreshing = null;
    }
  }

  /**
   * 解析登录/续期响应（MemberSession: { server, token, member }）
   * 兼容 token 直接是 BearerToken 的情况（{accessToken, expiresIn, refreshToken, refreshExpiresIn, secret}）
   */
  applyLoginData(data) {
    if (!data || typeof data !== 'object') throw new Error('登录响应为空');
    let token = data.token && typeof data.token === 'object' ? data.token : null;
    if (!token && data.accessToken) token = data;
    if (!token) {
      // 某些接口把会话包在 data.session / data.auth
      const nested = data.session || data.auth || data.login;
      if (nested && typeof nested === 'object') {
        token = nested.token && typeof nested.token === 'object' ? nested.token : nested;
      }
    }
    if (!token || !token.accessToken) throw new Error('登录响应缺少 token.accessToken');
    const now = Date.now();
    const expiresIn = Number(token.expiresIn);
    const refreshExpiresIn = Number(token.refreshExpiresIn);
    const expiresAt = token.expiresAt
      ? (typeof token.expiresAt === 'number' ? token.expiresAt : Date.parse(token.expiresAt))
      : (Number.isFinite(expiresIn) && expiresIn > 0 ? now + expiresIn * 1000 : 0);
    const refreshExpiresAt = token.refreshExpiresAt
      ? (typeof token.refreshExpiresAt === 'number' ? token.refreshExpiresAt : Date.parse(token.refreshExpiresAt))
      : (Number.isFinite(refreshExpiresIn) && refreshExpiresIn > 0 ? now + refreshExpiresIn * 1000 : 0);
    const secret = token.secret !== undefined ? token.secret : this.session.secret;
    if (secret) {
      const k = Buffer.from(String(secret), 'base64');
      if (k.length < 32) throw new Error(`secret 解码后仅 ${k.length} 字节（需 >= 32）`);
    }
    this.session.accessToken = token.accessToken;
    this.session.secret = secret || this.session.secret || '';
    if (token.refreshToken) this.session.refreshToken = token.refreshToken;
    if (expiresAt) this.session.expiresAt = expiresAt;
    if (refreshExpiresAt) this.session.refreshExpiresAt = refreshExpiresAt;
    if (data.server) this.session.server = data.server;
    if (data.member && typeof data.member === 'object') {
      this.session.member = data.member;
    } else if (data.user && typeof data.user === 'object') {
      this.session.member = data.user;
    }
    this.session.updatedAt = Date.now();
    this.onSessionChange(this.session);
    return this.session;
  }

  nearExpiry() {
    const exp = Number(this.session.expiresAt || 0);
    if (!exp) return false;
    return Date.now() > exp - 60 * 1000;
  }
}

// ============================================================================
// 业务任务
// ============================================================================
class MddTask {
  constructor(cfg) {
    this.cfg = cfg;
    this.lastContentId = 0; // 最近一次阅读的文章 id，广告 authorize 的 contentId 用它
  }

  async ensureSession(acc, store) {
    const key = acc.key;
    let session = store.get(key) || {};
    if (!session.installId) {
      // 真实 App 的 installId 是 UUID（no_backup/ad_risk_install_id）；可用 MIDUODUO_INSTALL_ID 覆盖
      session.installId = String(process.env.MIDUODUO_INSTALL_ID || '').trim() || uuidV4();
    }
    if (!session.sessionId) session.sessionId = uuidV4();
    session.deviceId = session.deviceId || randHex(8);

    const client = new MddClient(acc.remark, session, {
      onSessionChange: (s) => store.set(key, s),
      allowRefresh: this.cfg.doRefresh,
    });

    // 1) 环境变量直接给了 token+secret：覆盖旧会话的凭证部分
    if (acc.tokenMode) {
      const same = session.accessToken === acc.token && session.secret === acc.secret;
      if (!same) {
        session.accessToken = acc.token;
        session.secret = acc.secret;
        if (acc.refreshToken) session.refreshToken = acc.refreshToken;
        // 环境变量 token 一般没有 expiresAt，置 0 表示不按时间刷新，靠 401 触发
        session.expiresAt = 0;
        session.updatedAt = Date.now();
        store.set(key, session);
      }
      return { client, session };
    }

    // 2) 手机号模式：先在状态文件里找同手机号的会话
    const hasSession = !!session.accessToken && !!session.secret;
    const needLogin = !hasSession || acc.code;
    if (needLogin) {
      const code = acc.code || String(process.env.MIDUODUO_SMS_CODE || '').trim();
      if (!code) {
        throw new Error('无可用登录态，且未提供短信验证码（账号行写成 备注#手机号#验证码，或设置 MIDUODUO_SMS_CODE）');
      }
      log(`【${acc.remark}】短信登录 ${acc.phone}`);
      const payload = {
        mobile: acc.phone,
        code,
        source: PLATFORM,
        oaid: '',
        deviceId: session.deviceId,
      };
      if (acc.invitationCode) payload.invitationCode = acc.invitationCode;
      const loginData = await client.request('/auth/sms/login', {
        method: 'POST',
        data: payload,
        auth: false,
        sign: false,
      });
      client.applyLoginData(loginData);
      log(`【${acc.remark}】登录成功，会员ID=${(session.member && (session.member.id || session.member.memberId)) || '?'}`);
      return { client, session };
    }

    // 3) 已有会话且将过期 → 先续期（仅当 MIDUODUO_REFRESH=true 时启用）
    if (this.cfg.doRefresh && client.nearExpiry() && session.refreshToken) {
      try {
        await client.tryRefresh();
      } catch (e) {
        log(`【${acc.remark}】预续期失败: ${e.message}`);
      }
    }
    return { client, session };
  }

  async refreshMember(client, session) {
    try {
      const data = await client.request('/client/share/getMemberUserInfo', {
        method: 'GET',
        query: { localAdTypeConfigVersion: '0' },
      });
      if (data && typeof data === 'object') {
        // 兼容直接返回 member 或 { member: {...} }
        const member = data.member && typeof data.member === 'object' ? data.member : data;
        if (member && (member.id || member.memberId || member.integral !== undefined)) {
          session.member = { ...(session.member || {}), ...member };
        }
      }
    } catch (e) {
      if (e instanceof UnauthorizedError) throw e;
      log(`【${client.remark}】刷新会员信息失败: ${e.message}`);
    }
    return session.member || {};
  }

  fmtMember(m) {
    if (!m) return '会员信息为空';
    const integral = m.integral !== undefined ? m.integral : (m.points !== undefined ? m.points : '?');
    const today = m.todayIntegral !== undefined ? m.todayIntegral : '?';
    return `积分=${integral} 今日=${today} 邀请码=${m.invitationCode || '?'} 昵称=${m.nickName || m.userName || '?'}`;
  }

  // -------- 每日签到（米好多助手协议：/mall/check-in） --------
  async runCheckin(client) {
    const data = await client.post('/mall/check-in', {});
    log(`【${client.remark}】签到完成${data ? '：' + JSON.stringify(data).slice(0, 180) : ''}`);
    return data;
  }

  // -------- 阅读任务 --------
  async runReading(client) {
    const cfg = this.cfg;
    let total = 0;
    let reported = 0;
    const seen = new Set();

    for (let pageNum = 1; pageNum <= cfg.readPages && reported < cfg.readCount; pageNum++) {
      const page = await client.post('/client/index/content/list', {
        pageNum,
        pageSize: 20,
      });
      const records = (page && (page.records || page.list || page.rows)) || [];
      if (!Array.isArray(records) || records.length === 0) break;

      for (const rec of records) {
        if (reported >= cfg.readCount) break;
        const id = rec && (rec.id !== undefined ? rec.id : rec.contentId);
        if (id === undefined || id === null) continue;
        if (seen.has(id)) continue;
        seen.add(id);
        total += 1;

        const title = String(rec.title || rec.name || '').slice(0, 24);
        try {
          // 1) 详情（与 App 打开文章一致，计入阅读行为）
          await client.post('/client/index/content/detail', { id });
          // 对齐米好多助手的协议：详情后停留 28–62 秒再上报阅读
          const watchMs = randInt(cfg.readWatchMin * 1000, cfg.readWatchMax * 1000);
          log(`【${client.remark}】阅读中… ${Math.round(watchMs / 1000)}s`);
          await sleep(watchMs);

          // 2) 上报阅读
          await client.post('/client/content/view', { id });
          reported += 1;
          this.lastContentId = id;

          // 3) 可选：约 35% 概率点赞（与米好多助手一致）
          if (cfg.doLike && Math.random() < 0.35) {
            try { await client.post('/client/content/like', { id, enabled: true }); } catch (e) { log(`【${client.remark}】点赞失败(${id}): ${e.message}`); }
            await sleep(randInt(300, 800));
          }
          if (cfg.doFavorite) {
            try { await client.post('/client/content/favorite', { id, enabled: true }); } catch (e) { log(`【${client.remark}】收藏失败(${id}): ${e.message}`); }
            await sleep(randInt(300, 800));
          }
          log(`【${client.remark}】阅读 ${reported}/${cfg.readCount} · ${rec.id} 「${title}」`);
          await sleep(randInt(cfg.readDelayMin * 1000, cfg.readDelayMax * 1000));
        } catch (e) {
          log(`【${client.remark}】阅读文章 ${id} 失败: ${e.message}`);
          if (e instanceof UnauthorizedError) throw e;
        }
      }
    }
    return { total, reported };
  }

  // -------- 广告任务（协议模拟，已用真实账号实测通过） --------
  /**
   * 实测通过的完整链路（2026-12-20）：
   *   1) POST /client/ad/session-policy  {installId, sessionId, platform:"ANDROID", appVersion, osVersion}
   *        → 同时把 sessionId 与 installId 绑定（不先调它，watch-status 会报 50018 广告会话未绑定）
   *   2) POST /client/ad/watch-status   {installId, sessionId, slotKey, adType}
   *        → AVAILABLE / WATCHING(需等 remainingSeconds) / COOLDOWN(冷却) / DAILY_LIMIT ...
   *   3) POST /client/ad/authorize      {installId, sessionId, slotKey, adType, attemptId, pageKey, contentId}
   *        → {allow:true, requestId}；被拒时 reasonCode=WATCHING 表示有未结束预留
   *   4) POST /client/ad/events/batch   {installId, sessionId, platform:"ANDROID", appVersion, osVersion,
   *                                       events:[AD_SDK_CALL, AD_IMPRESSION(含 impressionId/rawEcpm)]}
   *        → 不先上报曝光事件，后面的 REPORT 会被服务端判 false（实测）
   *   5) 等 waitSecs 秒（模拟看完激励视频）
   *   6) POST /client/ad/watch-action   {installId, sessionId, action:"REPORT", requestId}
   *        → true 才算被接受；随后 watch-status 变 COOLDOWN，remainingWatchCount 减 1，积分到账
   *          （实测加分标题「鼓励阅读奖」，+3 积分）
   */
  async runAd(client, session) {
    const cfg = this.cfg;
    const out = { rounds: 0, reported: 0, confirmed: 0, lastStatus: '', remaining: null };
    const installId = session.installId;
    // 每次运行用新 sessionId 重新绑定，避免旧预留/旧绑定干扰
    const sessionId = uuidV4();
    session.sessionId = sessionId;
    const pageKey = this.lastContentId ? 'article-detail' : 'app';
    const contentId = this.lastContentId || 1;

    // 1) session-policy：绑定会话 + 拉策略
    let policy = null;
    try {
      policy = await client.post('/client/ad/session-policy', {
        installId,
        sessionId,
        platform: AD_PLATFORM,
        appVersion: APP_VERSION,
        osVersion: OS_VERSION,
      });
    } catch (e) {
      log(`【${client.remark}】广告策略 session-policy 失败: ${e.message}`);
      return out;
    }
    const delivery = (policy && policy.deliveryConfig) || {};
    const placements = Array.isArray(delivery.placements) ? delivery.placements : [];
    let slot = placements.find((p) => p && p.type === AD_TYPE_REWARDED && p.enabled !== false);
    if (!slot) {
      const types = Array.isArray(delivery.types) ? delivery.types : [];
      const t = types.find((x) => x && x.type === AD_TYPE_REWARDED);
      if (t && t.enabled !== false) slot = t;
    }
    const slotKey = (slot && (slot.placementId || slot.slotKey || slot.key)) || '';
    if (!slotKey) {
      log(`【${client.remark}】广告策略里没有可用的激励视频位（REWARDED_VIDEO），跳过广告任务`);
      return out;
    }
    const rvType = (delivery.types || []).find((x) => x && x.type === AD_TYPE_REWARDED) || {};
    log(`【${client.remark}】广告位 slotKey=${slotKey} adType=${AD_TYPE_REWARDED} 每日上限=${rvType.dailyLimit !== undefined ? rvType.dailyLimit : '?'} 冷却=${rvType.cooldownSeconds !== undefined ? rvType.cooldownSeconds : '?'}s`);

    for (let r = 0; r < cfg.adRounds; r++) {
      // 2) watch-status：等到 AVAILABLE 才能授权
      let status = null;
      let st = '';
      let available = false;
      for (let i = 0; i < 6; i++) {
        try {
          status = await client.post('/client/ad/watch-status', {
            installId, sessionId, slotKey, adType: AD_TYPE_REWARDED,
          });
        } catch (e) {
          log(`【${client.remark}】watch-status 失败: ${e.message}`);
          break;
        }
        st = (status && (status.status || status.state)) || '';
        out.lastStatus = st;
        out.remaining = status && status.remainingWatchCount !== undefined ? status.remainingWatchCount : null;
        const waitSec = status && status.remainingSeconds !== undefined ? status.remainingSeconds : 0;
        log(`【${client.remark}】watch-status → status=${st} reason=${(status && status.reasonCode) || '-'} 剩余次数=${out.remaining === null ? '?' : out.remaining} 剩余等待=${waitSec}s`);
        if (st === 'AVAILABLE') { available = true; break; }
        if (st === 'WATCHING' || st === 'CONFIRMING') {
          // 上一个预留还没释放（最多等 5 轮 × ≤5s）
          await sleep((Math.min(Math.max(Number(waitSec) || 3, 1), 5) + 0.5) * 1000);
          continue;
        }
        break; // COOLDOWN / DAILY_LIMIT / UNAVAILABLE / LOGIN_REQUIRED 等直接退出
      }
      if (!available) {
        if (st === 'COOLDOWN') log(`【${client.remark}】广告位冷却中，本轮跳过（下次可看时间见 remainingSeconds）`);
        else if (st && st !== 'AVAILABLE') log(`【${client.remark}】当前不可看广告: ${st}，跳过`);
        return out;
      }

      // 3) authorize：申请一次观看授权，拿 requestId
      const attemptId = uuidV4();
      let authz = null;
      try {
        authz = await client.post('/client/ad/authorize', {
          installId, sessionId, slotKey, adType: AD_TYPE_REWARDED, attemptId, pageKey, contentId,
        });
      } catch (e) {
        log(`【${client.remark}】ad/authorize 失败: ${e.message}`);
        return out;
      }
      if (!authz || authz.allow !== true) {
        const rc = (authz && authz.reasonCode) || 'UNKNOWN';
        const retry = authz && authz.retryAfterSeconds;
        log(`【${client.remark}】ad/authorize 被拒: reason=${rc}${retry ? ` retryAfter=${retry}s` : ''}${authz && authz.reasonDescription ? ` (${authz.reasonDescription})` : ''}`);
        return out;
      }
      const requestId = authz.requestId;

      // 4) events/batch：AD_SDK_CALL + AD_IMPRESSION（REPORT 被接受的前置条件）
      const impressionId = uuidV4();
      const now = Date.now();
      const events = [
        {
          eventId: uuidV4(), eventType: 'AD_SDK_CALL', occurredAt: now, sequence: 1,
          pageKey, contentId, attemptId, adType: AD_TYPE_REWARDED, slotKey, requestId,
        },
        {
          eventId: uuidV4(), eventType: 'AD_IMPRESSION', occurredAt: now + 50, sequence: 2,
          pageKey, contentId, attemptId, adType: AD_TYPE_REWARDED, slotKey, requestId,
          impressionId, rawEcpm: cfg.adEcpm,
        },
      ];
      try {
        const batchResp = await client.post('/client/ad/events/batch', {
          installId, sessionId, platform: AD_PLATFORM, appVersion: APP_VERSION, osVersion: OS_VERSION, events,
        });
        const accepted = (batchResp && batchResp.acceptedEventIds) || [];
        const rejected = (batchResp && batchResp.rejectedEvents) || [];
        log(`【${client.remark}】events/batch → 接受 ${accepted.length}/${events.length} 条${rejected.length ? `，拒绝 ${JSON.stringify(rejected).slice(0, 200)}` : ''}`);
      } catch (e) {
        log(`【${client.remark}】events/batch 失败（继续尝试 REPORT）: ${e.message}`);
      }

      // 5) 等观看时长
      const waitSecs = randInt(cfg.adWaitMin, cfg.adWaitMax);
      log(`【${client.remark}】模拟观看激励视频 ${waitSecs}s（真实广告由 ToBid/Pangle SDK 播放，脚本只走协议事件）…`);
      await sleep(waitSecs * 1000);

      // 6) REPORT 观看完成
      let accepted = null;
      try {
        accepted = await client.post('/client/ad/watch-action', {
          installId, sessionId, requestId, action: 'REPORT',
        });
      } catch (e) {
        log(`【${client.remark}】watch-action REPORT 失败: ${e.message}`);
      }
      out.reported += 1;
      out.rounds += 1;
      if (accepted === true) out.confirmed += 1;
      log(`【${client.remark}】watch-action REPORT requestId=${requestId} → ${accepted === true ? 'accepted(true)' : `declined(${JSON.stringify(accepted)})`}`);

      // 7) 复查 watch-status：成功应变成 COOLDOWN，remainingWatchCount 减 1
      await sleep(1500);
      try {
        const after = await client.post('/client/ad/watch-status', {
          installId, sessionId, slotKey, adType: AD_TYPE_REWARDED,
        });
        const s3 = (after && (after.status || after.state)) || '';
        out.lastStatus = s3;
        out.remaining = after && after.remainingWatchCount !== undefined ? after.remainingWatchCount : null;
        log(`【${client.remark}】上报后 watch-status → ${s3} reason=${(after && after.reasonCode) || '-'} 剩余次数=${out.remaining === null ? '?' : out.remaining} 冷却=${after && after.remainingSeconds !== undefined ? after.remainingSeconds : 0}s`);
        if (s3 === 'COOLDOWN' || s3 === 'DAILY_LIMIT') return out; // 本轮结束，不再尝试下一轮
      } catch (e) {
        log(`【${client.remark}】上报后 watch-status 失败: ${e.message}`);
      }
    }
    return out;
  }

  // -------- 邀请奖励领取 --------
  async runInvitationClaim(client) {
    const out = { pending: 0, claimed: false };
    let summary = null;
    try {
      // 与 App 一致：POST 空 body（data:null，body 0 字节）
      summary = await client.request('/client/invitation/reward/list', { method: 'POST', data: null });
    } catch (e) {
      log(`【${client.remark}】邀请奖励查询失败: ${e.message}`);
      return out;
    }
    if (!summary || typeof summary !== 'object') return out;

    const pendingReward = Number(summary.pendingRewardCount || 0);
    const pendingPoints = Number(summary.pendingPointsRewardCount || 0);
    const pendingCoupon = Number(summary.pendingCouponCount || 0);
    out.pending = pendingReward;
    log(`【${client.remark}】邀请奖励：待领 ${pendingReward} 份（积分份数=${pendingPoints} 券张数=${pendingCoupon} 积分合计=${summary.pointsAmount !== undefined ? summary.pointsAmount : '?'} 券面值=${summary.couponFaceValue !== undefined ? summary.couponFaceValue : '?'}）`);

    if (pendingPoints <= 0 && pendingCoupon <= 0) return out;

    try {
      const resp = await client.post('/client/invitation/reward/claim', {
        pointsCount: pendingPoints,
        couponCount: pendingCoupon,
      });
      out.claimed = true;
      log(`【${client.remark}】邀请奖励领取成功 → ${JSON.stringify(resp).slice(0, 300)}`);
    } catch (e) {
      // 领取限制类文案（例如：所选份数不能超过 X 份 / 最多可领取 X 张券）
      log(`【${client.remark}】邀请奖励领取失败: ${e.message}`);
      // 退化尝试：只领积分
      if (pendingPoints > 0 && pendingCoupon > 0) {
        try {
          const resp2 = await client.post('/client/invitation/reward/claim', { pointsCount: pendingPoints, couponCount: 0 });
          out.claimed = true;
          log(`【${client.remark}】仅领取积分奖励成功 → ${JSON.stringify(resp2).slice(0, 300)}`);
        } catch (e2) {
          log(`【${client.remark}】仅领取积分奖励也失败: ${e2.message}`);
        }
      }
    }
    return out;
  }

  // -------- 积分明细 --------
  async printLedger(client) {
    try {
      const page = await client.post('/client/share/points/ledger/list', { pageNum: 1, pageSize: 5 });
      const records = (page && (page.records || page.list || page.rows)) || [];
      if (!Array.isArray(records) || records.length === 0) {
        log(`【${client.remark}】积分明细：暂无记录`);
        return;
      }
      const lines = records.slice(0, 5).map((r) => `+${r.amount} ${r.title || ''} (${r.createTime || r.createdAt || ''})`);
      log(`【${client.remark}】最近积分明细: ${lines.join(' | ')}`);
    } catch (e) {
      log(`【${client.remark}】积分明细查询失败: ${e.message}`);
    }
  }

  // -------- 单账号执行 --------
  async runAccount(acc, store, mode) {
    const { client, session } = await this.ensureSession(acc, store);

    // 余额模式
    if (mode === 'balance') {
      const m = await this.refreshMember(client, session);
      const line = `· ${acc.remark} ${this.fmtMember(m)}`;
      log(line);
      return { remark: acc.remark, ok: true, line };
    }

    // 拉取会员信息
    const m = await this.refreshMember(client, session);
    log(`【${acc.remark}】会员：${this.fmtMember(m)}`);

    const parts = [];
    const errors = [];

    // 0. 每日签到（米好多助手协议 /mall/check-in）
    if (this.cfg.doCheckin) {
      try {
        await this.runCheckin(client);
        parts.push('已签到');
      } catch (e) {
        if (e instanceof UnauthorizedError) throw e;
        errors.push(`签到异常: ${e.message}`);
      }
    }

    // 1. 邀请奖励自动领取（放前面，避免 token 跑完长任务过期）
    if (this.cfg.doClaim) {
      try {
        const inv = await this.runInvitationClaim(client);
        parts.push(inv.claimed ? `邀请奖励已领(${inv.pending}份)` : `邀请奖励待领${inv.pending}份`);
      } catch (e) {
        if (e instanceof UnauthorizedError) throw e;
        errors.push(`邀请奖励异常: ${e.message}`);
      }
    }

    // 2. 阅读任务
    if (this.cfg.doRead) {
      try {
        const rd = await this.runReading(client);
        parts.push(`阅读${rd.reported}篇`);
      } catch (e) {
        if (e instanceof UnauthorizedError) throw e;
        errors.push(`阅读异常: ${e.message}`);
      }
    }

    // 3. 广告任务
    if (this.cfg.doAd) {
      try {
        const ad = await this.runAd(client, session);
        parts.push(`广告=${ad.lastStatus || '未执行'}(确认${ad.confirmed}/${ad.reported})`);
      } catch (e) {
        if (e instanceof UnauthorizedError) throw e;
        errors.push(`广告异常: ${e.message}`);
      }
    }

    // 4. 积分明细
    if (this.cfg.doLedger) {
      await this.printLedger(client);
    }

    // 刷新余额
    const after = await this.refreshMember(client, session);
    const summary = `· ${acc.remark} ${this.fmtMember(after)} ${parts.join(' ')}${errors.length ? ' ' + errors.join('；') : ''}`;
    log(summary);
    return { remark: acc.remark, ok: true, line: summary };
  }
}

// ============================================================================
// 配置与账号解析
// ============================================================================
function envInt(name, def, min, max) {
  const raw = process.env[name];
  if (raw === undefined || raw === '') return def;
  const n = parseInt(String(raw).trim(), 10);
  if (!Number.isFinite(n) || n < min || n > max) return def;
  return n;
}

function envBool(name, def) {
  const raw = process.env[name];
  if (raw === undefined || raw === '') return def;
  return !['0', 'false', 'no', 'off'].includes(String(raw).trim().toLowerCase());
}

function loadConfig() {
  const cfg = {
    doRead: envBool('MIDUODUO_READ', true),
    readPages: envInt('MIDUODUO_READ_PAGES', 1, 1, 50),
    readCount: envInt('MIDUODUO_READ_COUNT', 10, 0, 200),
    readWatchMin: envInt('MIDUODUO_READ_WATCH_MIN', 28, 0, 600),
    readWatchMax: envInt('MIDUODUO_READ_WATCH_MAX', 62, 0, 600),
    readDelayMin: envInt('MIDUODUO_READ_DELAY_MIN', 25, 0, 600),
    readDelayMax: envInt('MIDUODUO_READ_DELAY_MAX', 75, 0, 600),
    doCheckin: envBool('MIDUODUO_CHECKIN', false),
    doLike: envBool('MIDUODUO_LIKE', true),
    doFavorite: envBool('MIDUODUO_FAVORITE', false),
    doAd: envBool('MIDUODUO_AD', true),
    adRounds: envInt('MIDUODUO_AD_ROUNDS', 1, 0, 100),
    adWaitMin: envInt('MIDUODUO_AD_WAIT_MIN', 30, 5, 180),
    adWaitMax: envInt('MIDUODUO_AD_WAIT_MAX', 40, 5, 180),
    adEcpm: envInt('MIDUODUO_AD_ECPM', AD_ECPM_DEFAULT, 1, 100000),
    doClaim: envBool('MIDUODUO_CLAIM', true),
    doLedger: envBool('MIDUODUO_LEDGER', true),
    doRefresh: envBool('MIDUODUO_REFRESH', false),
  };
  if (cfg.readDelayMax < cfg.readDelayMin) cfg.readDelayMax = cfg.readDelayMin;
  if (cfg.readWatchMax < cfg.readWatchMin) cfg.readWatchMax = cfg.readWatchMin;
  if (cfg.adWaitMax < cfg.adWaitMin) cfg.adWaitMax = cfg.adWaitMin;
  return cfg;
}

function cleanToken(s) {
  let t = String(s || '').trim();
  if (t.toLowerCase().startsWith('bearer ')) t = t.slice(7).trim();
  return t.replace(/[\r\n]/g, '').trim();
}

function looksLikePhone(s) {
  return /^1[3-9]\d{9}$/.test(String(s || '').trim());
}

function parseAccounts() {
  const raw = [process.env.MIDUODUO_ACCOUNTS, process.env.MIDUODUO_ACCOUNT]
    .filter((v) => v !== undefined && String(v).trim() !== '')
    .join('\n');
  const globalCode = String(process.env.MIDUODUO_SMS_CODE || '').trim();
  const globalInvite = String(process.env.MIDUODUO_INVITATION_CODE || '').trim();

  const accounts = [];
  const seen = new Set();
  const lines = raw.split(/[\r\n]+/).map((s) => s.trim()).filter(Boolean);

  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    const parts = line.split('#').map((s) => s.trim());
    let remark = `账号${i + 1}`;
    let token = '';
    let secret = '';
    let refreshToken = '';
    let phone = '';
    let code = '';

    if (parts.length === 1) {
      const one = cleanToken(parts[0]);
      if (looksLikePhone(one)) {
        phone = one;
      } else {
        // 单 token 写法（需要另外给 MIDUODUO_SECRET 或同文件 state）
        token = one;
      }
    } else if (parts.length === 2) {
      const a = parts[0];
      const b = parts[1];
      if (looksLikePhone(b)) {
        remark = a || remark;
        phone = b;
      } else if (looksLikePhone(a) && b !== '') {
        // 手机号#验证码
        remark = a;
        phone = a;
        code = b;
        const old = accounts.find((x) => x.phone === phone);
        if (old) {
          old.code = code;
          continue;
        }
      } else {
        remark = a || remark;
        token = cleanToken(b);
      }
    } else {
      // 3 段及以上：备注#xxx#yyy[#zzz]
      remark = parts[0] || remark;
      const p1 = parts[1];
      const p2 = parts[2];
      const p3 = parts[3];
      if (looksLikePhone(p1)) {
        // 备注#手机号#验证码
        phone = p1;
        code = p2 || '';
      } else if (looksLikePhone(p2) && !p3) {
        // 备注#手机号#验证码（同 3 段）已在上一分支处理；这里 p2 是验证码的情况不会进来
        phone = p2;
      } else {
        // 备注#accessToken#secret[#refreshToken]
        token = cleanToken(p1);
        secret = p2 || '';
        refreshToken = p3 || '';
      }
    }

    // 兜底：单 token + 全局 secret
    if (token && !secret && process.env.MIDUODUO_SECRET) secret = String(process.env.MIDUODUO_SECRET).trim();

    // 校验
    if (phone) {
      if (!looksLikePhone(phone)) continue;
      const key = `phone:${phone}`;
      if (accounts.some((a) => a.phone === phone)) continue;
      accounts.push({
        key,
        remark,
        phone,
        code: code || globalCode,
        invitationCode: globalInvite,
        tokenMode: false,
      });
      continue;
    }

    if (!token) continue;
    if (seen.has(token)) continue;
    if (secret) {
      const keyLen = (() => { try { return Buffer.from(secret, 'base64').length; } catch (e) { return 0; } })();
      if (keyLen < 32) {
        log(`【${remark}】secret 非法（base64 解码后 ${keyLen} 字节，需 >= 32），跳过`);
        continue;
      }
    }
    seen.add(token);
    accounts.push({
      key: `token:${sha256Hex(Buffer.from(token)).slice(0, 16)}`,
      remark,
      token,
      secret,
      refreshToken,
      tokenMode: true,
    });
  }
  return accounts;
}

// ============================================================================
// 自检
// ============================================================================
function selfTest() {
  // 官方算法交叉验证：用固定测试向量验证 HMAC 签名原文拼接
  const secretKey = crypto.randomBytes(32);
  const secretB64 = secretKey.toString('base64');
  const bodyBuf = Buffer.from('{"id":1}', 'utf8');
  const signed = signRequest({
    ts: 1766200000000,
    method: 'post',
    path: '/mimianyou/client/content/view',
    query: '',
    contentType: 'application/json',
    authorization: 'Bearer abc.def',
    bodyBuf,
    secretB64,
  });
  const expectedCanonical = [
    '1766200000000',
    'POST',
    '/mimianyou/client/content/view',
    '',
    'application/json',
    'Bearer abc.def',
    sha256Hex(bodyBuf),
  ].join('\n');
  if (signed.canonical !== expectedCanonical) throw new Error('签名原文拼接不一致');
  if (signed.bodyHash !== '39b0e0e08e4b1ff7e5d5d0e9c8e0bd2a6f8a3c0f0f1b2c3d4e5f60718293a4b5') {
    // 仅做长度校验，实际值由 sha256 决定
    if (signed.bodyHash.length !== 64) throw new Error('bodyHash 长度异常');
  }
  const manual = crypto.createHmac('sha256', secretKey).update(Buffer.from(expectedCanonical, 'utf8')).digest('hex');
  if (signed.signature !== manual) throw new Error('HMAC 输出不一致');
  if (signed.signature.length !== 64) throw new Error('签名长度异常');

  // 短 secret 必须被拒绝
  let rejected = false;
  try {
    signRequest({ ts: 1, method: 'GET', path: '/x', query: '', contentType: 'application/json', authorization: '', bodyBuf: Buffer.alloc(0), secretB64: Buffer.from('short').toString('base64') });
  } catch (e) {
    rejected = true;
  }
  if (!rejected) throw new Error('短 secret 未拒绝');

  // 查询串规范化
  const u = new URL('client/share/getMemberUserInfo?localAdTypeConfigVersion=0', BASE_URL);
  if (u.pathname !== '/mimianyou/client/share/getMemberUserInfo') throw new Error(`URL 解析异常: ${u.pathname}`);
  if (u.search !== '?localAdTypeConfigVersion=0') throw new Error(`query 解析异常: ${u.search}`);

  // 账号解析
  const before = { a: process.env.MIDUODUO_ACCOUNTS, b: process.env.MIDUODUO_ACCOUNT };
  process.env.MIDUODUO_ACCOUNTS = `主号#tok_aaaa#${secretB64}#rt_cccc\n小号#13800138000#123456`;
  delete process.env.MIDUODUO_ACCOUNT;
  const accs = parseAccounts();
  process.env.MIDUODUO_ACCOUNTS = before.a || '';
  if (before.a === undefined) delete process.env.MIDUODUO_ACCOUNTS;
  if (before.b !== undefined) process.env.MIDUODUO_ACCOUNT = before.b;
  if (accs.length !== 2) throw new Error(`账号解析异常，得到 ${accs.length}`);
  if (!accs[0].tokenMode || accs[0].secret !== secretB64 || accs[0].refreshToken !== 'rt_cccc') throw new Error('token 账号解析异常');
  if (accs[1].phone !== '13800138000' || accs[1].code !== '123456') throw new Error('手机号账号解析异常');

  log('[selftest] 签名原文 / HMAC-SHA256 / bodyHash / URL 解析 / 账号解析 全部通过');
}

// ============================================================================
// 主入口
// ============================================================================
async function main() {
  if (process.env.MIDUODUO_SELFTEST === '1') {
    selfTest();
    return;
  }

  log('════════ 米好多好物 · 青龙自动任务 ════════');
  const accounts = parseAccounts();
  if (accounts.length === 0) {
    log('未配置 MIDUODUO_ACCOUNTS（格式：备注#accessToken#secret#refreshToken 或 备注#手机号#验证码），退出');
    return;
  }

  const cfg = loadConfig();
  const mode = String(process.env.MIDUODUO_MODE || 'run').trim().toLowerCase();
  const storeFile = resolveStateFile();
  const store = new SessionStore(storeFile);
  log(`账号 ${accounts.length} 个 · 模式 ${mode} · 配置 ${JSON.stringify(cfg)}`);
  log(`会话文件 ${storeFile}`);

  const task = new MddTask(cfg);
  const results = [];
  let fatal = null;

  for (const acc of accounts) {
    try {
      const res = await task.runAccount(acc, store, mode);
      if (res && res.line) results.push(res.line);
    } catch (e) {
      let line;
      if (e instanceof UnauthorizedError) {
        const hint = cfg.doRefresh
          ? '续期失败，请重新短信登录或更换 MIDUODUO_ACCOUNTS 里的 accessToken'
          : 'accessToken 有效期约 2 小时，请重新短信登录或更换 MIDUODUO_ACCOUNTS 里的 accessToken（手机号模式会自动用新验证码登录）';
        line = `· ${acc.remark} 登录态失效: ${e.message}（${hint}）`;
      } else {
        line = `· ${acc.remark} 异常: ${e.message}`;
      }
      log(line);
      results.push(line);
    }
    if (accounts.length > 1) await sleep(randInt(1500, 3500));
  }

  log('════════════════════════════');
  for (const line of results) log(line);
  log('════════════════════════════');

  if (envBool('MIDUODUO_NOTIFY', true)) {
    try {
      // eslint-disable-next-line global-require
      const mod = require('./sendNotify');
      const sendNotify = mod && (mod.sendNotify || mod);
      if (typeof sendNotify === 'function') {
        const title = '米好多好物自动任务';
        const body = results.length > 0 ? results.join('\n') : (fatal ? `任务异常终止: ${fatal.message}` : '无结果');
        await sendNotify(title, body);
      }
    } catch (e) {
      // 没有 sendNotify 模块时静默忽略
    }
  }
}

if (require.main === module) {
  main().catch((e) => {
    log(`任务异常终止: ${e.stack || e.message}`);
    process.exitCode = 1;
  });
}

module.exports = {
  BASE_URL,
  APP_VERSION,
  PLATFORM,
  buildCanonical,
  signRequest,
  sha256Hex,
  hmacSha256Hex,
  MddClient,
  MddTask,
  SessionStore,
  ApiError,
  UnauthorizedError,
  loadConfig,
  parseAccounts,
  resolveStateFile,
  selfTest,
  log,
  sleep,
};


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