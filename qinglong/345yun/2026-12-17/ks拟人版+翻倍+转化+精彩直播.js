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
===============================================================================================
 代码由 AI 生成或来源于网络公开资源拼接，仅供学习参考、技术研究与交流使用。
 请勿用于违反法律法规或平台规则的行为。
 用户须对自身行为负责。因不当使用造成的任何损失或法律责任，均由用户自行承担。
===============================================================================================

  ks双端拟人版 · 环境变量配置说明
===============================================================================================

【必填变量】
  ksck  账号信息，每行一个账号，格式：备注#Cookie#salt#代理(可选)
        示例：备注#kuaishou.api_st=xxx;userId=xxx;...#abc123#socks5://u:p@1.2.3.4:1080

--------------------------------------------------------------------------------
【任务控制】
  KS_TASKS             指定执行的任务，多个用英文逗号分隔
                       可选：box、look、search、live
                       默认：box,look,search

  KS_ROUNDS            每个账号执行的总轮数
                       默认：5        ★拟人版已从 35 降到 5

  KS_CONCURRENCY       并发账号数量，最大 200
                       默认：1        ★拟人版默认单账号串行

--------------------------------------------------------------------------------
【拟人化核心参数】★本版重点
  KS_WATCH_MIN         主广告最短观看时长（秒）
                       默认：60       ★拟人版从 40 提到 60

  KS_WATCH_MAX         主广告最长观看时长（秒）
                       默认：90       ★拟人版从 55 提到 90

  KS_WATCH_EXTRA_MIN   观看后额外停留最短时间（秒）★新增
                       默认：20       模拟看完还留在页面上

  KS_WATCH_EXTRA_MAX   观看后额外停留最长时间（秒）★新增
                       默认：40

  KS_CONTINUE_AFTER_MAIN   主广告后追加几次
                       默认：2        ★拟人版从 3 降到 2

  KS_CONTINUE_AFTER_BREAK  追加几次后插入"不追加"的一次★新增
                       默认：2        看完 2 次追加就纯看一次不追加

  KS_REST_AFTER_TASK   任务之间的休息（秒，最小,最大）★新增
                       默认：60,180   1到3分钟

  KS_REST_AFTER_ROUND  轮次之间的休息（秒，最小,最大）★新增
                       默认：300,900  5到15分钟

  KS_LONG_REST_EVERY   每几轮做一次长休息★新增
                       默认：2

  KS_LONG_REST_MIN     长休息最短时间（分钟）★新增
                       默认：10

  KS_LONG_REST_MAX     长休息最长时间（分钟）★新增
                       默认：30

--------------------------------------------------------------------------------
【功能开关】
  KS_AD_CLICK          是否模拟广告点击行为（true/false）  默认：true
  KS_RAISE_ENABLE      是否开启养号浏览（true/false）      默认：true
  KS_AUTO_CHANGE_DID   是否开启自动换DID（true/false）     默认：true
  KS_CONTINUE_ENABLE   是否开启追加广告（true/false）      默认：true
  KS_LOW_COIN_CHANGE_DID  是否开启低金币自动换DID（true/false）  默认：true
  KS_EXTRA_TASK_ENABLE 是否开启额外任务（突破2500上限）（true/false）  默认：true

--------------------------------------------------------------------------------
【低金币换DID配置】
  KS_LOW_COIN_THRESHOLD          单次广告金币低于此值视为低金币  默认：5
  KS_LOW_COIN_CONTINUOUS_LIMIT   连续低金币达到此次数后换DID     默认：3

--------------------------------------------------------------------------------
【自动换DID配置】
  KS_DID_MAX_COUNT     单账号最大换DID次数        默认：15
  KS_DID_DELAY_MIN     换DID后等待最短时间（毫秒）默认：1000
  KS_DID_DELAY_MAX     换DID后等待最长时间（毫秒）默认：3000

--------------------------------------------------------------------------------
【风控/低收益保护】
  KS_LOW_REWARD        低收益判断阈值（金币数）        默认：10
  KS_LOW_REWARD_LIMIT  连续低收益达到此次数后自动换DID 默认：6
  KS_AD_FAIL_LIMIT     广告获取连续失败达到此次数后换DID 默认：8
  KS_1COIN_LIMIT       连续获得1金币达到此次数后换DID    默认：10

--------------------------------------------------------------------------------
【搜索广告配置】
  KS_SEARCH_KEYWORDS   搜索广告使用的关键词，多个用英文逗号分隔
                       默认：短剧小说,热门视频,美食教程,生活小技巧,搞笑段子,影视解说
===============================================================================================
*/

console.log("最低2.1代理，5.0家庭住宅，容易黑挂代理 http://www.canghaiip.com/#/register?invitation=tigerzhao")

// ===================== 1. 依赖引入 =====================
const dns = require("dns");
const querystring = require("querystring");
const axios = require("axios");
const { SocksProxyAgent } = require("socks-proxy-agent");

// ===================== 2. 全局核心配置 =====================
dns.setDefaultResultOrder("ipv4first");
const DNS_SERVERS = ["114.114.114.114", "223.5.5.5", "8.8.8.8"];
dns.setServers(DNS_SERVERS);

// 签名服务
const SIGN_API = {
  KUAISHOU: process.env.KS_SERVER || "https://ksjsbtest.i996.me",
  NEBULA: process.env.KS_SERVER || "https://ksjsbtest.i996.me"
};

const SEARCH_CONFIG = {
  KEYWORDS: process.env.KS_SEARCH_KEYWORDS?.split(",").map(k => k.trim()).filter(Boolean)
    || ["短剧小说", "热门视频", "美食教程", "生活小技巧", "搞笑段子", "影视解说"]
};

// ===================== 任务组合控制 =====================
const TASK_NAME_MAP = { box: "宝箱广告", look: "看广告得金币", search: "搜索广告", live: "精彩直播" };
const VALID_TASK_KEYS = ["box", "look", "search", "live"];
const DEFAULT_TASK_KEYS = ["box", "look", "search"];

function parseTaskList() {
  const taskEnv = process.env.KS_TASKS;
  if (!taskEnv || taskEnv.trim() === "") {
    return { list: [...DEFAULT_TASK_KEYS], names: DEFAULT_TASK_KEYS.map(t => TASK_NAME_MAP[t]).join("、") };
  }
  const inputTasks = taskEnv.split(",").map(t => t.trim().toLowerCase()).filter(Boolean)
    .filter(t => VALID_TASK_KEYS.includes(t));
  if (inputTasks.length === 0) {
    return { list: [...DEFAULT_TASK_KEYS], names: DEFAULT_TASK_KEYS.map(t => TASK_NAME_MAP[t]).join("、") };
  }
  return { list: inputTasks, names: inputTasks.map(t => TASK_NAME_MAP[t]).join("、") };
}
const TASK_CONFIG = parseTaskList();

// ===================== 范围解析工具 =====================
function parseRange(envVal, defMin, defMax) {
  if (!envVal) return [defMin, defMax];
  const parts = String(envVal).split(",").map(x => parseInt(x.trim()));
  if (parts.length === 2 && !isNaN(parts[0]) && !isNaN(parts[1])) return parts;
  return [defMin, defMax];
}

// ===================== 拟人化核心配置 ★ =====================
const HUMAN_CONFIG = {
  // 主广告观看时长（秒）
  WATCH_MIN: parseInt(process.env.KS_WATCH_MIN) || 60,
  WATCH_MAX: parseInt(process.env.KS_WATCH_MAX) || 90,
  // 看完后的额外停留（秒）——模拟人看完还没划走
  WATCH_EXTRA_MIN: parseInt(process.env.KS_WATCH_EXTRA_MIN) || 20,
  WATCH_EXTRA_MAX: parseInt(process.env.KS_WATCH_EXTRA_MAX) || 40,
  // 追加策略
  CONTINUE_AFTER_MAIN: parseInt(process.env.KS_CONTINUE_AFTER_MAIN) || 2,
  CONTINUE_AFTER_BREAK: parseInt(process.env.KS_CONTINUE_AFTER_BREAK) || 2,
  // 追加广告观看时长
  CONTINUE_WATCH_MIN: parseInt(process.env.KS_CONTINUE_WATCH_MIN) || 50,
  CONTINUE_WATCH_MAX: parseInt(process.env.KS_CONTINUE_WATCH_MAX) || 75,
  // 任务之间休息（秒）
  REST_AFTER_TASK: parseRange(process.env.KS_REST_AFTER_TASK, 60, 180),
  // 轮次之间休息（秒）
  REST_AFTER_ROUND: parseRange(process.env.KS_REST_AFTER_ROUND, 300, 900),
  // 长休息
  LONG_REST_EVERY: parseInt(process.env.KS_LONG_REST_EVERY) || 2,
  LONG_REST_MIN: parseInt(process.env.KS_LONG_REST_MIN) || 10,
  LONG_REST_MAX: parseInt(process.env.KS_LONG_REST_MAX) || 30,
  // 行为随机化
  SWIPE_RATE: parseFloat(process.env.KS_SWIPE_RATE) || 0.85,
  AD_CLICK_RATE: parseFloat(process.env.KS_AD_CLICK_RATE) || 0.7,
  INTERACT_DELAY_MIN: parseInt(process.env.KS_INTERACT_DELAY_MIN) || 800,
  INTERACT_DELAY_MAX: parseInt(process.env.KS_INTERACT_DELAY_MAX) || 2500,
};

// ===================== 功能总开关 =====================
const FUNCTION_CONFIG = {
  AD_CLICK_ENABLE: process.env.KS_AD_CLICK !== "false",
  RAISE_ACCOUNT_ENABLE: process.env.KS_RAISE_ENABLE !== "false",
  AUTO_CHANGE_DID_ENABLE: process.env.KS_AUTO_CHANGE_DID !== "false",
  CONTINUE_AD_ENABLE: process.env.KS_CONTINUE_ENABLE !== "false",
  LOW_COIN_CHANGE_DID_ENABLE: process.env.KS_LOW_COIN_CHANGE_DID !== "false",
  EXTRA_TASK_ENABLE: process.env.KS_EXTRA_TASK_ENABLE !== "false",
};

// ===================== 参数配置 =====================
const LOW_COIN_CONFIG = {
  THRESHOLD: parseInt(process.env.KS_LOW_COIN_THRESHOLD) || 5,
  CONTINUOUS_LIMIT: parseInt(process.env.KS_LOW_COIN_CONTINUOUS_LIMIT) || 3,
};

const AUTO_CHANGE_DID_CONFIG = {
  MAX_CHANGE_COUNT: parseInt(process.env.KS_DID_MAX_COUNT) || 15,
  CHANGE_DELAY_MIN: parseInt(process.env.KS_DID_DELAY_MIN) || 1000,
  CHANGE_DELAY_MAX: parseInt(process.env.KS_DID_DELAY_MAX) || 3000,
};

const GLOBAL_CONFIG = {
  TOTAL_ROUNDS: parseInt(process.env.KS_ROUNDS) || 5,   // ★ 默认 5 轮
  CONCURRENCY: Math.min(parseInt(process.env.KS_CONCURRENCY) || 1, 200),  // ★ 默认单账号
  LOW_REWARD_THRESHOLD: parseInt(process.env.KS_LOW_REWARD) || 10,
  LOW_REWARD_LIMIT: parseInt(process.env.KS_LOW_REWARD_LIMIT) || 6,
  AD_FAIL_LIMIT: parseInt(process.env.KS_AD_FAIL_LIMIT) || 8,
  CONTINUOUS_1COIN_LIMIT: parseInt(process.env.KS_1COIN_LIMIT) || 10,
};

// ===================== 精彩直播配置 =====================
const LIVE_CONFIG = {
  WATCH_MIN: parseInt(process.env.KS_LIVE_WATCH_MIN) || 65,
  WATCH_MAX: parseInt(process.env.KS_LIVE_WATCH_MAX) || 95,
  ANTISPAM_REST: parseInt(process.env.KS_LIVE_ANTISPAM_REST) || 15,
  ANTISPAM_MAX: parseInt(process.env.KS_LIVE_ANTISPAM_MAX) || 3,
  APPEND_ENABLED: process.env.KS_LIVE_APPEND !== "0",
  APPEND_MAX: parseInt(process.env.KS_LIVE_APPEND_MAX) || 0,
  AD_DETAIL_LOG: process.env.KS_LIVE_AD_LOG !== "false",
};

// ===================== 3. 日志系统 =====================
const Log = {
  COLOR: {
    RESET: "\x1b[0m", BOLD: "\x1b[1m",
    PRIMARY: "\x1b[1;38;5;75m", SUCCESS: "\x1b[1;38;5;48m",
    WARNING: "\x1b[1;38;5;214m", ERROR: "\x1b[1;38;5;196m",
    REWARD: "\x1b[1;38;5;220m", SECONDARY: "\x1b[1;38;5;145m",
    GRAY: "\x1b[1;38;5;242m", WHITE: "\x1b[1;38;5;255m",
  },
  time: () => {
    const now = new Date();
    const h = String(now.getHours()).padStart(2, '0');
    const m = String(now.getMinutes()).padStart(2, '0');
    const s = String(now.getSeconds()).padStart(2, '0');
    return `${Log.COLOR.GRAY}[${h}:${m}:${s}]${Log.COLOR.RESET}`;
  },
  line: (length = 56, char = "─") => `${Log.COLOR.GRAY}${char.repeat(length)}${Log.COLOR.RESET}`,
  banner: () => {
    console.log(`\n${Log.line(60)}`);
    console.log(`${Log.COLOR.PRIMARY}${Log.COLOR.BOLD}║   ☆ ks双端 拟人版 V1 ☆   ║${Log.COLOR.RESET}`.padStart(68, " "));
    console.log(`${Log.COLOR.SECONDARY}║   慢速拟人 · 防风控优先   ║${Log.COLOR.RESET}`.padStart(68, " "));
    console.log(Log.line(60));
  },
  title: (text) => console.log(`\n${Log.line()}\n${Log.COLOR.PRIMARY}${Log.COLOR.BOLD}★  ${text}  ★${Log.COLOR.RESET}\n${Log.line()}`),
  subTitle: (text) => console.log(`\n${Log.COLOR.SECONDARY}▶  ${text}${Log.COLOR.RESET}`),
  accountHeader: (index, total, remark, platform) => {
    console.log(`\n${Log.line()}`);
    console.log(`${Log.COLOR.PRIMARY}📱 账号 ${index}/${total} | ${remark} | ${platform}${Log.COLOR.RESET}`);
    console.log(Log.line());
  },
  progress: (current, total) => {
    const percent = Math.floor((current / total) * 100);
    const filled = Math.floor(percent / 5);
    const bar = `${"█".repeat(filled)}${"░".repeat(20 - filled)}`;
    return `${Log.COLOR.GRAY}[${bar}] ${current}/${total} (${percent}%)${Log.COLOR.RESET}`;
  },
  info: (text) => console.log(`${Log.time()} ${Log.COLOR.PRIMARY}[信息]${Log.COLOR.RESET} ${text}`),
  success: (text) => console.log(`${Log.time()} ${Log.COLOR.SUCCESS}[成功]${Log.COLOR.RESET} ${text}`),
  reward: (text) => console.log(`${Log.time()} ${Log.COLOR.REWARD}[收益]${Log.COLOR.RESET} ${Log.COLOR.BOLD}${text}${Log.COLOR.RESET}`),
  ad: (text) => {
    const short = text.length > 42 ? text.slice(0, 42) + "..." : text;
    console.log(`${Log.time()} ${Log.COLOR.SECONDARY}[广告]${Log.COLOR.RESET} ${short}`);
  },
  warn: (text) => console.log(`${Log.time()} ${Log.COLOR.WARNING}[警告]${Log.COLOR.RESET} ${text}`),
  error: (text) => console.log(`${Log.time()} ${Log.COLOR.ERROR}[错误]${Log.COLOR.RESET} ${text}`),
  sleep: (seconds, reason) => console.log(`${Log.time()} ${Log.COLOR.GRAY}[休息]${Log.COLOR.RESET} ${reason || "等待"} ${seconds}秒`),
  summaryTable: (results) => {
    Log.title("全账号执行汇总");
    const totalReward = results.reduce((sum, r) => sum + r.totalReward, 0);
    const successCount = results.filter(r => r.success).length;
    const avgReward = results.length ? Math.round(totalReward / results.length) : 0;

    results.forEach(res => {
      const status = res.success ? `${Log.COLOR.SUCCESS}✓${Log.COLOR.RESET}` : `${Log.COLOR.ERROR}✗${Log.COLOR.RESET}`;
      console.log(`  ${status} ${String(res.index).padEnd(2)} ${res.remark.padEnd(14)} ${res.platform.padEnd(8)} ${Log.COLOR.REWARD}${String(res.totalReward).padStart(6)}金币${Log.COLOR.RESET}`);
    });
    console.log(Log.line());
    console.log(`  总账号: ${results.length} | 成功: ${successCount} | 总收益: ${Log.COLOR.REWARD}${totalReward} 金币${Log.COLOR.RESET} | 平均: ${Log.COLOR.WHITE}${avgReward} 金币${Log.COLOR.RESET}`);
    console.log(Log.line() + "\n");
  },
  formatTime: (ms) => {
    const s = Math.floor(ms / 1000);
    const m = Math.floor(s / 60);
    const h = Math.floor(m / 60);
    if (h > 0) return `${h}时${m % 60}分${s % 60}秒`;
    if (m > 0) return `${m}分${s % 60}秒`;
    return `${s}秒`;
  }
};

// ===================== 4. 广告解析系统 =====================
const AdParser = {
  invalidTexts: new Set(["立即下载", "免费下载", "了解详情", "查看详情", "立即安装", "立即体验", "下载", "查看", "预约", "领取", "去看看", "了解更多"]),
  addValidContent: (set, content) => {
    if (!content || typeof content !== 'string') return;
    const clean = content.trim();
    if (clean.length < 2 || AdParser.invalidTexts.has(clean)) return;
    set.add(clean);
  },
  parse: (adRawData) => {
    if (!adRawData) return {
      title: "无广告数据", expectedCoin: 1, creativeId: "", llsid: "", hasRewardEnd: false,
      isMultiple: false, multiple: 1, baseCoin: 1, hasExtraTask: false
    };
    const result = {
      title: "", expectedCoin: 1, creativeId: "", llsid: "", hasRewardEnd: false,
      isMultiple: false, multiple: 1, baseCoin: 1, hasExtraTask: false
    };
    result.creativeId = adRawData.ad?.creativeId || "";
    result.llsid = (adRawData.exp_tag || "").split("/")[1]?.split("_")?.[0] || "";

    try {
      const extData = JSON.parse(adRawData.ad?.extData || "{}");
      result.expectedCoin = Math.floor(Number(extData.awardCoin) || 0);
    } catch (e) { }
    if (result.expectedCoin === 0) {
      const inspire = adRawData.ad?.adDataV2?.inspirePersonalize || adRawData.ad?.adDataV2?.inspireAdInfo?.inspirePersonalize;
      result.expectedCoin = Math.floor(Number(inspire?.awardValue || inspire?.neoValue || 1));
    }

    try {
      let inspireInfo = null;
      const ad = adRawData.ad || {};
      if (adRawData.liveInspireAwardInfo) inspireInfo = adRawData.liveInspireAwardInfo;
      else if (ad.liveInspireAwardInfo) inspireInfo = ad.liveInspireAwardInfo;
      else if (ad.adDataV2?.inspireAdInfo?.liveInspireAwardInfo) inspireInfo = ad.adDataV2.inspireAdInfo.liveInspireAwardInfo;

      if (inspireInfo && inspireInfo.enableLiveInspireAwardCoinMultiple === true) {
        const amount = inspireInfo.liveInspireAwardCoinAmount;
        if (amount && amount > 0) {
          result.isMultiple = true;
          result.multiple = inspireInfo.liveInspireAwardCoinMultiple;
          result.baseCoin = inspireInfo.liveInspireAwardCoinCount;
          result.expectedCoin = Math.floor(Number(amount));
        }
      }
    } catch (e) { }

    try {
      const templates = adRawData.ad?.adDataV2?.templateDatas;
      if (templates && Array.isArray(templates)) {
        result.hasExtraTask = templates.some(t => t.resourceType === 1);
      }
    } catch (e) { }

    const contentPool = new Set();
    const ad = adRawData.ad || {};
    const adDataV2 = ad.adDataV2 || {};
    const product = adDataV2.product || ad.product || {};
    if (product.name) AdParser.addValidContent(contentPool, product.name);
    if (adDataV2.adTitle) AdParser.addValidContent(contentPool, adDataV2.adTitle);
    if (adDataV2.mainTitle) AdParser.addValidContent(contentPool, adDataV2.mainTitle);
    if (ad.title) AdParser.addValidContent(contentPool, ad.title);
    if (adRawData.caption) AdParser.addValidContent(contentPool, adRawData.caption);
    const contentList = Array.from(contentPool);
    result.title = contentList[0] || "无有效广告标题";
    result.hasRewardEnd = adDataV2.onceAgainRewardInfo?.hasMore || false;
    return result;
  }
};

// ===================== 5. 工具函数 =====================
function generateMatchDID(originalDid) {
  try {
    if (!originalDid || originalDid.trim() === "") {
      let rand = "";
      const hex = "0123456789abcdef";
      for (let i = 0; i < 16; i++) rand += hex.charAt(Math.floor(Math.random() * hex.length));
      return "ANDROID_" + rand;
    }
    const original = originalDid.trim();
    const prefix = original.match(/^([^0-9a-f]*)/)?.[1] || "ANDROID_";
    const len = original.length - prefix.length;
    const hexChars = "0123456789abcdef";
    let newPart = "";
    for (let i = 0; i < len; i++) newPart += hexChars.charAt(Math.floor(Math.random() * hexChars.length));
    const newDid = prefix + newPart;
    return newDid.length === original.length ? newDid : original;
  } catch (e) { return originalDid; }
}

const Tool = {
  maskProxy: (proxy) => {
    if (!proxy) return "直连";
    try {
      const m = proxy.match(/^(socks5:\/\/)([^:@]+)(?::([^@]+))?@(.+)$/);
      return m ? `${m[1]}${m[2]}:***@${m[4]}` : proxy;
    } catch (e) { return proxy; }
  },
  sleep: (minMs, maxMs = minMs) => {
    const delay = Math.floor(Math.random() * (maxMs - minMs) + minMs);
    return new Promise(resolve => setTimeout(resolve, delay));
  },
  sleepSec: (min, max = min) => {
    const sec = Math.floor(Math.random() * (max - min) + min);
    return new Promise(resolve => setTimeout(resolve, sec * 1000));
  },
  randomCoord: (min, max) => Math.floor(Math.random() * (max - min) + min),
  randomRate: (rate) => Math.random() < rate,
  checkProxyIP: async (proxy) => {
    const urls = ["https://ip.3322.net", "http://icanhazip.com"];
    for (const url of urls) {
      try {
        const agent = new SocksProxyAgent(proxy, { timeout: 6000 });
        const res = await axios.get(url, { timeout: 6000, httpAgent: agent, httpsAgent: agent });
        return res.data.trim().match(/\b(?:\d{1,3}\.){3}\d{1,3}\b/)?.[0];
      } catch (e) { continue; }
    }
    return null;
  },
  checkLocalIP: async () => {
    try {
      const res = await axios.get("https://ip.3322.net", { timeout: 3000, proxy: false });
      return res.data.trim().match(/\b(?:\d{1,3}\.){3}\d{1,3}\b/)?.[0] || "127.0.0.1";
    } catch (e) { return "127.0.0.1"; }
  },
  request: async (options, proxy = null) => {
    try {
      const opts = {
        method: options.method || "GET", url: options.url,
        headers: options.headers || {}, data: options.body || options.form,
        timeout: options.timeout || 10000, validateStatus: () => true
      };
      if (proxy) {
        const agent = new SocksProxyAgent(proxy, { timeout: 8000 });
        opts.httpAgent = agent; opts.httpsAgent = agent;
      } else opts.proxy = false;
      if (options.form && options.method === "POST" && !opts.headers["Content-Type"]) {
        opts.headers["Content-Type"] = "application/x-www-form-urlencoded; charset=UTF-8";
        opts.data = querystring.stringify(options.form);
      }
      const resp = await axios(opts);
      return { body: resp.data, status: resp.status };
    } catch (e) { return { body: null, status: 0, error: e.message }; }
  }
};

const Sign = {
  getEncSign: async (base64Data, platformType, cookie, salt, remark) => {
    try {
      const { body } = await Tool.request({
        method: "POST",
        url: `${SIGN_API[platformType]}/api/atlas`,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          json: base64Data,
          cookie: cookie || "",
          salt: salt || "",
          remark: remark || ""
        }),
        timeout: 60000
      });
      if (body?.ok) {
        return { encdata: body.encData, sign: body.sign };
      }
      return null;
    } catch (e) { return null; }
  },
  

  getNsSign: async (reqInfo, platformType) => {
    try {
      const { body } = await Tool.request({
        method: "POST",
        url: `${SIGN_API[platformType]}/api/sign`,
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          path: reqInfo.urlpath,
          data: reqInfo.reqdata,
          salt: reqInfo.salt,
          cookie: reqInfo.cookie || "",
          remark: reqInfo.remark || ""
        }),
        timeout: 30000
      });
      if (body?.ok) {
        return {
          sig: body.sig,
          __NStokensig: body.tokensig,
          __NS_sig3: body.sig3,
          __NS_xfalcon: body.xfalcon || ""
        };
      }
      return null;
    } catch (e) { return null; }
  }
};

// ===================== 7. 平台配置 =====================
const Platform = {
  KUAISHOU: {
    type: "KUAISHOU", name: "快手普通版",
    userInfoUrl: "https://encourage.kuaishou.com/rest/wd/encourage/account/basicInfo",
    host: "encourage.kuaishou.com", adClientKey: "3c2cd3f3", reportClientKey: "3c2cd3f3",
    tasks: {
      box: { name: "宝箱广告", businessId: 604, posId: 20345, subPageId: 100024063, requestSceneType: 1, taskType: 1, pageId: 100011251 },
      look: { name: "看广告得金币", businessId: 671, posId: 24068, subPageId: 100026368, requestSceneType: 1, taskType: 1, pageId: 100011251 },
      search: {
        name: "搜索广告", businessId: 7077, posId: 216267, subPageId: 100161535, pageId: 10014, requestSceneType: 1, taskType: 2,
        linkUrl: "eyJwYWdlSWQiOjEwMDE0LCJzdWJQYWdlSWQiOjEwMDE2MTUzNSwicG9zSWQiOjIxNjI2NywiYnVzaW5lc3NJZCI6NzA3NywiZXh0UGFyYW1zIjoiYzc4OWI1ZTAzMjMxOTUwZjcyM2ZjMWE1ZGJjYzgwNmYzMDE1OTcyZWE0Mzc2NmNlNDYwNTk2ZDgzMGVjNTE5MDM0OGEwNTlkOTA2NWYwZGY1ZjkwY2YwMjEwMGVhMmQzYzU0YjUyZDBlNGUxY2Q0NmMxN2ExZDU3YmRhY2EyMzVlM2U1NjYzN2JmZGQzMThiZWMzNTgzOWU1YzIxNWUyNzMzY2IyMzQ2ZGQ1NDYyODc1NDdlMjc4OWYxMjZjZWU5NWZhYzg4N2IxMzM2MzBlZTEzYTVmYTlhODYzNDYxODQ5MjM0NDk3ZGY3ZTRmOWYyYzk2ZjQ5YzViMGExNzQ2NGE2MGM0MDg1MzU2NTY2ZDc4NGIxYjY3NzY3MzYzYjg3IiwiY3VzdG9tRGF0YSI6eyJleGl0SW5mbyI6eyJ0b2FzdERlc2MiOm51bGwsInJvYXN0SW1nVXJsIjpudWxsfX0sInBlbmRhbnRUeXBlIjoxLCJkaXNwbGF5VHlwZSI6Miwic2luZ2xlUGFnZUlkIjowLCJzaW5nbGVTdWJQYWdlSWQiOjAsImNoYW5uZWwiOjAsImNvdW50ZG93blJlcG9ydCI6ZmFsc2UsInRoZW1lVHlwZSI6MCwibWl4ZWRBZCI6dHJ1ZSwiZnVsbE1peGVkIjp0cnVlLCJhdXRvUmVwb3J0Ijp0cnVlLCJmcm9tVGFza0NlbnRlciI6dHJ1ZSwic2VhcmNoSW5zcGlyZVNjaGVtZUluZm8iOm51bGwsImFtb3VudCI6MH0="
      },
      live: { name: "精彩直播", businessId: 101, posId: 5226, pageId: 100014023, subPageId: 100014024, requestSceneType: 1, taskType: 1 }
    }
  },
  NEBULA: {
    type: "NEBULA", name: "快手极速版",
    userInfoUrl: "https://nebula.kuaishou.com/rest/n/nebula/activity/earn/overview/basicInfo",
    host: "nebula.kuaishou.com", adClientKey: "2ac2a76d", reportClientKey: "2ac2a76d",
    tasks: {
      box: { name: "宝箱广告", pageId: 11101, subPageId: 100024064, businessId: 606, posId: 20346, requestSceneType: 1, taskType: 1 },
      look: { name: "看广告得金币", pageId: 11101, subPageId: 100026367, businessId: 672, posId: 24067, requestSceneType: 1, taskType: 1 },
      search: {
        name: "搜索广告", pageId: 11014, subPageId: 100161537, businessId: 7076, posId: 216268, requestSceneType: 1, taskType: 1,
        linkUrl: "eyJwYWdlSWQiOjExMDE0LCJzdWJQYWdlSWQiOjEwMDE2MTUzNywicG9zSWQiOjIxNjI2OCwiYnVzaW5lc3NJZCI6NzA3NiwiZXh0UGFyYW1zIjoiYjc4OWI1ZTAzMjMxOTUwZjcyM2ZjMWE1ZGJjYzgwNmYzMDE1OTcyZWE0Mzc2NmNlNDYwNTk2ZDgzMGVjNTE5MDM0OGEwNTlkOTA2NWYwZGY1ZjkwY2YwMjEwMGVhMmQzYzU0YjUyZDBlNGUxY2Q0NmMxN2ExZDU3YmRhY2EyMzVlM2U1NjYzN2JmZGQzMThiZWMzNTgzOWU1YzIxNWUyNzMzY2IyMzQ2ZGQ1NDYyODc1NDdlMjc4OWYxMjZjZWU5NWZhYzg4N2IxMzM2MzBlZTEzYTVmYTlhODYzNDYxODQ5MjM0NDk3ZGY3ZTRmOWYyYzk2ZjQ5YzViMGExNzQ2NGE2MGM0MDg1MzU2NTY2ZDc4NGIxYjY3NzY3MzYzYjg3IiwiY3VzdG9tRGF0YSI6eyJleGl0SW5mbyI6eyJ0b2FzdERlc2MiOm51bGwsInJvYXN0SW1nVXJsIjpudWxsfX0sInBlbmRhbnRUeXBlIjoxLCJkaXNwbGF5VHlwZSI6Miwic2luZ2xlUGFnZUlkIjowLCJzaW5nbGVTdWJQYWdlSWQiOjAsImNoYW5uZWwiOjAsImNvdW50ZG93blJlcG9ydCI6ZmFsc2UsInRoZW1lVHlwZSI6MCwibWl4ZWRBZCI6dHJ1ZSwiZnVsbE1peGVkIjp0cnVlLCJhdXRvUmVwb3J0Ijp0cnVlLCJmcm9tVGFza0NlbnRlciI6dHJ1ZSwic2VhcmNoSW5zcGlyZVNjaGVtZUluZm8iOm51bGwsImFtb3VudCI6MH0="
      },
      live: { name: "精彩直播", businessId: 75, posId: 2318, pageId: 100012060, subPageId: 100012061, requestSceneType: 1, taskType: 1 }
    }
  }
};

// ===================== 8. 真人模拟系统 =====================
const HumanSim = {
  // 广告交互（点击、滑动等）
  adInteract: async (adInfo, isContinue = false) => {
    if (!FUNCTION_CONFIG.AD_CLICK_ENABLE && !FUNCTION_CONFIG.RAISE_ACCOUNT_ENABLE) return;

    // 随机延迟后才开始交互（模拟人反应时间）
    await Tool.sleep(HUMAN_CONFIG.INTERACT_DELAY_MIN, HUMAN_CONFIG.INTERACT_DELAY_MAX);

    if (FUNCTION_CONFIG.AD_CLICK_ENABLE && Tool.randomRate(HUMAN_CONFIG.AD_CLICK_RATE)) {
      // 点击广告
      await Tool.sleep(500, 1500);
      // 停留观看（3-8秒）
      const stay = Tool.randomCoord(3000, 8000);
      await Tool.sleep(stay);

      // 60% 概率滑动页面
      if (Tool.randomRate(0.6)) {
        await HumanSim.pageScroll();
        await Tool.sleep(1000, 3000);
      }
      // 95% 概率返回
      if (Tool.randomRate(0.95)) await Tool.sleep(500, 1000);
    }

    // 85% 概率滑动
    if (Tool.randomRate(HUMAN_CONFIG.SWIPE_RATE)) {
      await HumanSim.pageScroll();
    }
  },

  // 模拟滑动（带随机停顿）
  pageScroll: async (count = 1) => {
    for (let i = 0; i < count; i++) {
      await Tool.sleep(300, 800);
      await Tool.sleep(200, 500);
    }
  },

  // 养号浏览
  raiseVideoBrowse: async () => {
    if (!FUNCTION_CONFIG.RAISE_ACCOUNT_ENABLE) return;
    Log.subTitle("养号浏览");
    const swipe = Tool.randomCoord(3, 6);   // ★ 从 2-5 提到 3-6
    for (let i = 0; i < swipe; i++) {
      // 每个视频看 8-18 秒（★ 从 5-15 提高）
      const watch = Tool.randomCoord(8000, 18000);
      await Tool.sleep(watch);
      // 30% 点赞
      if (Tool.randomRate(0.3)) await Tool.sleep(200, 600);
      // 20% 看评论
      if (Tool.randomRate(0.2)) {
        await Tool.sleep(1000, 3000);
        await HumanSim.pageScroll(2);
      }
      await Tool.sleep(300, 800);
    }
    Log.success(`养号完成，浏览${swipe}个视频`);
  },

  // ★ 新增：看完广告后的额外停留
  extraStay: async (reason) => {
    const sec = Tool.randomCoord(HUMAN_CONFIG.WATCH_EXTRA_MIN, HUMAN_CONFIG.WATCH_EXTRA_MAX);
    Log.sleep(sec, reason || "额外停留");
    await Tool.sleep(sec * 1000);
  }
};

// ===================== 9. 账号执行核心类 =====================
class KuaishouAccount {
  constructor(options) {
    const { index, total, remark, cookie, salt, proxy, platform } = options;
    this.index = index; this.total = total; this.remark = remark;
    this.originalCookie = cookie;
    this.cookie = cookie; this.salt = salt; this.proxy = proxy; this.platform = platform;
    this.taskConfig = platform.tasks;
    this.tasksToRun = TASK_CONFIG.list.filter(t => this.taskConfig[t]);
    this.currentTaskIndex = 0;
    this.adFailCount = 0;
    this.continuous1Coin = 0;
    this.lowRewardStreak = 0;
    this.changeDidCount = 0;
    this.stopAll = false;
    this.taskLimit = {};
    this.taskStats = {};
    this.taskTotalProfit = 0;
    this.continuousLowCoinCount = 0;
    this.tasksToRun.forEach(task => {
      this.taskStats[task] = { success: 0, failed: 0, reward: 0 };
      this.taskLimit[task] = false;
    });
    this.userInfo = { nickname: "未知昵称", coin: 0, cash: 0 };
    this.exitIP = "";
    this.parseCookie();
    if (this.tasksToRun.length === 0) {
      this.stopAll = true;
    }
  }

  getImpExt(task) {
    if (task.name.includes("搜索")) {
      const word = SEARCH_CONFIG.KEYWORDS[Math.floor(Math.random() * SEARCH_CONFIG.KEYWORDS.length)];
      return JSON.stringify({
        openH5AdCount: 2, sessionLookedCompletedCount: "1", sessionType: "1",
        searchKey: word, triggerType: "2", disableReportToast: "true",
        businessEnterAction: "7", neoParams: task.linkUrl || ""
      });
    }
    return "{}";
  }

  parseCookie() {
    try {
      this.mod = this.cookie.match(/mod=([^;]+)/)?.[1] || "Xiaomi(23116PN5BC)";
      this.egid = this.cookie.match(/egid=([^;]+)/)?.[1] || "";
      this.did = this.cookie.match(/did=([^;]+)/)?.[1] || "";
      this.originalDid = this.did;
      this.userId = this.cookie.match(/userId=([^;]+)/)?.[1] || "";
      this.apiSt = this.cookie.match(/kuaishou\.api_st=([^;]+)/)?.[1] || "";
      const _defaultAppver = "13.9.10.44644";
      const _cookieAppver = this.cookie.match(/appver=([^;]+)/)?.[1];
      const _appverMajor = _cookieAppver ? parseFloat(_cookieAppver) : 0;
      this.appver = (_cookieAppver && _appverMajor < 14.0) ? _cookieAppver : _defaultAppver;
      this.queryBase = `mod=${this.mod}&appver=${this.appver}&egid=${this.egid}&did=${this.did}`;
    } catch (e) { this.stopAll = true; }
  }

  async changeDid(reason) {
    if (!FUNCTION_CONFIG.AUTO_CHANGE_DID_ENABLE) return false;
    if (this.changeDidCount >= AUTO_CHANGE_DID_CONFIG.MAX_CHANGE_COUNT) {
      Log.warn(`换DID已达上限${AUTO_CHANGE_DID_CONFIG.MAX_CHANGE_COUNT}次，停止更换`);
      return false;
    }
    try {
      const oldDid = this.did;
      const newDid = generateMatchDID(oldDid);
      if (newDid.length !== oldDid.length) return false;

      this.did = newDid;
      this.cookie = this.cookie.replace(/did=[^;]+/, `did=${newDid}`);
      this.queryBase = `mod=${this.mod}&appver=${this.appver}&egid=${this.egid}&did=${this.did}`;

      this.continuous1Coin = 0;
      this.lowRewardStreak = 0;
      this.adFailCount = 0;
      this.continuousLowCoinCount = 0;
      this.changeDidCount++;
      Log.warn(`触发换DID | 原因: ${reason} | 累计${this.changeDidCount}次`);
      await Tool.sleep(AUTO_CHANGE_DID_CONFIG.CHANGE_DELAY_MIN, AUTO_CHANGE_DID_CONFIG.CHANGE_DELAY_MAX);
      return true;
    } catch (e) {
      this.cookie = this.originalCookie;
      this.parseCookie();
      return false;
    }
  }

  async initIP() {
    try {
      if (this.proxy) {
        const ip = await Tool.checkProxyIP(this.proxy);
        if (ip) {
          this.exitIP = ip;
          Log.info(`代理: ${Tool.maskProxy(this.proxy)} | 出口IP: ${ip}`);
        } else {
          this.proxy = null;
          this.exitIP = await Tool.checkLocalIP();
          Log.warn(`代理连接失败，切换直连 | IP: ${this.exitIP}`);
        }
      } else {
        this.exitIP = await Tool.checkLocalIP();
        Log.info(`直连模式 | IP: ${this.exitIP}`);
      }
    } catch (e) { this.stopAll = true; }
  }

  async getUserInfo() {
    try {
      const { body } = await Tool.request({
        method: "GET", url: this.platform.userInfoUrl,
        headers: { Host: this.platform.host, "User-Agent": "kwai-android aegon/3.56.0", Cookie: this.cookie },
        timeout: 8000
      }, this.proxy);
      if (body?.result === 1 && body.data) {
        this.userInfo = this.platform.type === "KUAISHOU"
          ? {
            nickname: body.data.userData?.nickname || "未知昵称",
            coin: Math.floor(Number(body.data.coinAmount) || 0),
            cash: Number(body.data.cashAmountDisplay) || 0
          }
          : {
            nickname: body.data.userData?.nickname || "未知昵称",
            coin: Math.floor(Number(body.data.totalCoin) || 0),
            cash: Number(body.data.allCash) || 0
          };
        this.remark = this.userInfo.nickname;
        Log.success(`登录成功 | ${this.userInfo.nickname} | 金币: ${this.userInfo.coin} | 余额: ${this.userInfo.cash.toFixed(2)}元`);
        return true;
      }
      Log.error(`Cookie已过期或无效`);
      this.stopAll = true;
      return false;
    } catch (e) {
      Log.error(`获取用户信息失败: ${e.message}`);
      this.stopAll = true;
      return false;
    }
  }

  async getAdInfo(taskKey) {
    const task = this.taskConfig[taskKey];
    if (!task) return null;
    const adUrl = "/rest/e/reward/mixed/ad";
    const commonData = {
      encData: "|encData|", sign: "|sign|", cs: "false",
      client_key: this.platform.adClientKey, videoModelCrowdTag: "1_23",
      os: "android", "kuaishou.api_st": this.apiSt
    };
    const deviceData = {
      earphoneMode: "1", mod: this.mod, appver: this.appver, isp: "CUCC",
      language: "zh-cn", ud: this.userId, did_tag: "0", net: "WIFI",
      kcv: "1599", app: "0", kpf: "ANDROID_PHONE", ver: "11.6",
      android_os: "0", boardPlatform: "pineapple", kpn: this.platform.type,
      androidApiLevel: "35", country_code: "cn", sys: "ANDROID_15",
      sw: "1080", sh: "2400", abi: "arm64", userRecoBit: "0"
    };
    const impData = {
      appInfo: {
        appId: this.platform.type === "KUAISHOU" ? "kuaishou" : "kuaishou_nebula",
        name: this.platform.name,
        packageName: this.platform.type === "KUAISHOU" ? "com.smile.gifmaker" : "com.kuaishou.nebula",
        version: this.appver, versionCode: -1
      },
      deviceInfo: { osType: 1, osVersion: "15", deviceId: this.did, screenSize: { width: 1080, height: 2249 }, ftt: "" },
      userInfo: { userId: this.userId, age: 0, gender: "" },
      impInfo: [{
        pageId: task.pageId || 100011251, subPageId: task.subPageId, action: 0,
        browseType: task.name.includes("搜索") ? 4 : 3,
        impExtData: this.getImpExt(task), mediaExtData: "{}"
      }]
    };
    const base64Imp = Buffer.from(JSON.stringify(impData)).toString("base64");
    const encSign = await Sign.getEncSign(base64Imp, this.platform.type, this.cookie, this.salt, this.remark);
    if (!encSign) { this.adFailCount++; return null; }
    commonData.encData = encSign.encdata;
    commonData.sign = encSign.sign;
    const postData = querystring.stringify(commonData) + "&" + querystring.stringify(deviceData);
    const nsSign = await Sign.getNsSign({ urlpath: adUrl, reqdata: postData, salt: this.salt, cookie: this.cookie, remark: this.remark }, this.platform.type);
    if (!nsSign) { this.adFailCount++; return null; }
    const reqQuery = {
      ...deviceData, sig: nsSign.sig, __NS_sig3: nsSign.__NS_sig3,
      __NS_xfalcon: nsSign.__NS_xfalcon, __NStokensig: nsSign.__NStokensig
    };
    const finalUrl = `https://api.e.kuaishou.com${adUrl}?${querystring.stringify(reqQuery)}`;
    const { body } = await Tool.request({
      method: "POST", url: finalUrl,
      headers: {
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        Host: "api.e.kuaishou.com", "User-Agent": "kwai-android aegon/3.56.0",
        Cookie: this.cookie
      },
      form: commonData, timeout: 10000
    }, this.proxy);
    if (body?.errorMsg === "OK" && body.feeds?.[0]) {
      this.adFailCount = 0;
      return AdParser.parse(body.feeds[0]);
    }
    this.adFailCount++;
    if (this.adFailCount >= GLOBAL_CONFIG.AD_FAIL_LIMIT) {
      await this.changeDid(`广告连续失败${GLOBAL_CONFIG.AD_FAIL_LIMIT}次`);
    }
    return null;
  }

  async genReportSign(cid, llsid, task, adInfo) {
    try {
      const neoInfos = [{
        creativeId: cid, extInfo: "", llsid,
        requestSceneType: task.requestSceneType, taskType: task.taskType,
        watchExpId: "", watchStage: 0
      }];
      if (FUNCTION_CONFIG.EXTRA_TASK_ENABLE && adInfo.hasExtraTask) {
        neoInfos.push({
          clientExtInfo: '{"serialPaySuccess":false}', creativeId: cid, extInfo: "", llsid,
          adExtInfo: "", materialTime: 0, watchAdTime: 0,
          requestSceneType: task.requestSceneType, taskType: 3, watchExpId: "", watchStage: 0
        });
      }
      const bizStr = JSON.stringify({
        businessId: task.businessId, endTime: Date.now(), extParams: "", mediaScene: "video",
        neoInfos: neoInfos, pageId: task.pageId || 100011251, posId: task.posId,
        reportType: 0, sessionId: "", startTime: Date.now() - 30000, subPageId: task.subPageId
      });
      const postData = `bizStr=${encodeURIComponent(bizStr)}&cs=false&client_key=${this.platform.reportClientKey}`;
      const fullData = `${this.queryBase}&${postData}`;
      const sign = await Sign.getNsSign({ urlpath: "/rest/r/ad/task/report", reqdata: fullData, salt: this.salt, cookie: this.cookie, remark: this.remark }, this.platform.type);
      return sign ? { sign, postData } : null;
    } catch (e) { return null; }
  }

  async submitReport(cid, llsid, taskKey, adInfo, isContinue = false) {
    const task = this.taskConfig[taskKey];
    const signData = await this.genReportSign(cid, llsid, task, adInfo);
    if (!signData) return { success: false, reward: 0 };
    const { sign, postData } = signData;
    const finalUrl = `https://api.e.kuaishou.com/rest/r/ad/task/report?${this.queryBase}&sig=${sign.sig}&__NS_sig3=${sign.__NS_sig3}&__NS_xfalcon=${sign.__NS_xfalcon}&__NStokensig=${sign.__NStokensig}`;
    const { body } = await Tool.request({
      method: "POST", url: finalUrl,
      headers: {
        "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        Host: "api.e.kuaishou.com", "User-Agent": "kwai-android aegon/3.56.0",
        Cookie: this.cookie
      },
      form: querystring.parse(postData), timeout: 10000
    }, this.proxy);
    if (body?.result === 1) {
      const coin = Math.floor(Number(body.data?.neoAmount) || 0);
      this.taskStats[taskKey].reward += coin;
      this.taskTotalProfit += coin;
      this.userInfo.coin += coin;

      if (FUNCTION_CONFIG.LOW_COIN_CHANGE_DID_ENABLE && !isContinue && coin > 0) {
        if (coin < LOW_COIN_CONFIG.THRESHOLD) {
          this.continuousLowCoinCount++;
          if (this.continuousLowCoinCount >= LOW_COIN_CONFIG.CONTINUOUS_LIMIT) {
            await this.changeDid(`连续${this.continuousLowCoinCount}次低金币(<${LOW_COIN_CONFIG.THRESHOLD})`);
          }
        } else this.continuousLowCoinCount = 0;
      }
      if (!isContinue) {
        coin === 1 ? this.continuous1Coin++ : this.continuous1Coin = 0;
        coin <= GLOBAL_CONFIG.LOW_REWARD_THRESHOLD ? this.lowRewardStreak++ : this.lowRewardStreak = 0;
        if (this.continuous1Coin >= GLOBAL_CONFIG.CONTINUOUS_1COIN_LIMIT) {
          await this.changeDid(`连续${GLOBAL_CONFIG.CONTINUOUS_1COIN_LIMIT}次1金币`);
        }
        if (this.lowRewardStreak >= GLOBAL_CONFIG.LOW_REWARD_LIMIT) {
          await this.changeDid(`连续${GLOBAL_CONFIG.LOW_REWARD_LIMIT}次低收益`);
        }
      }
      this.taskStats[taskKey].success++;
      return { success: true, reward: coin, hasRewardEnd: adInfo.hasRewardEnd };
    }
    if ([20107, 20108, 1003, 415].includes(body?.result)) {
      Log.warn(`【${task.name}】今日已达上限`);
      this.taskLimit[taskKey] = true;
      return { success: false, reward: 0, limit: true };
    }
    this.taskStats[taskKey].failed++;
    return { success: false, reward: 0 };
  }

  buildRewardTags(adInfo) {
    const tags = [];
    if (adInfo.isMultiple) tags.push(`${adInfo.baseCoin}×${adInfo.multiple}翻倍`);
    if (FUNCTION_CONFIG.EXTRA_TASK_ENABLE && adInfo.hasExtraTask) tags.push("突破上限");
    return tags.length ? ` | ${tags.join(" | ")}` : "";
  }

  // ============ 宝箱广告 ★拟人化 ============
  async runBoxTask() {
    const taskKey = "box";
    const task = this.taskConfig[taskKey];
    if (this.taskLimit[taskKey] || this.stopAll) return { success: false };

    Log.subTitle(`执行【${task.name}】`);
    const adInfo = await this.getAdInfo(taskKey);
    if (!adInfo) { Log.warn(`广告获取失败，跳过`); return { success: false }; }

    Log.ad(adInfo.title);
    Log.info(`预计: ${adInfo.expectedCoin}金币${this.buildRewardTags(adInfo)}`);

    // ★ 观看时长 60-90 秒
    const watchTime = Tool.randomCoord(HUMAN_CONFIG.WATCH_MIN, HUMAN_CONFIG.WATCH_MAX);
    Log.info(`观看 ${watchTime}秒...`);

    await HumanSim.adInteract(adInfo);
    await Tool.sleep(watchTime * 1000);

    // ★ 看完后额外停留 20-40 秒
    await HumanSim.extraStay("看完停留");

    const res = await this.submitReport(adInfo.creativeId, adInfo.llsid, taskKey, adInfo);
    if (res.success) {
      Log.reward(`完成 | +${res.reward}金币 | 累计: ${this.taskStats[taskKey].reward}金币`);
    }
    return res;
  }

  // ============ 看广告得金币 ★拟人化（含追加+不追加交替）============
  async runLookTask() {
    const taskKey = "look";
    const task = this.taskConfig[taskKey];
    if (this.taskLimit[taskKey] || this.stopAll) return { success: false };

    Log.subTitle(`执行【${task.name}】`);
    const adInfo = await this.getAdInfo(taskKey);
    if (!adInfo) { Log.warn(`广告获取失败，跳过`); return { success: false }; }

    Log.ad(adInfo.title);
    Log.info(`预计: ${adInfo.expectedCoin}金币${this.buildRewardTags(adInfo)}`);

    // 主广告
    const watchTime = Tool.randomCoord(HUMAN_CONFIG.WATCH_MIN, HUMAN_CONFIG.WATCH_MAX);
    Log.info(`观看 ${watchTime}秒...`);

    await HumanSim.adInteract(adInfo);
    await Tool.sleep(watchTime * 1000);
    await HumanSim.extraStay("看完停留");

    const mainRes = await this.submitReport(adInfo.creativeId, adInfo.llsid, taskKey, adInfo);
    if (!mainRes.success) return mainRes;
    Log.reward(`主广告完成 | +${mainRes.reward}金币`);

    let totalReward = mainRes.reward;

    // ★ 追加策略：看完 N 次追加后，看 1 次"不追加"的
    if (FUNCTION_CONFIG.CONTINUE_AD_ENABLE && HUMAN_CONFIG.CONTINUE_AFTER_MAIN > 0) {
      const afterMain = HUMAN_CONFIG.CONTINUE_AFTER_MAIN;
      const afterBreak = HUMAN_CONFIG.CONTINUE_AFTER_BREAK;

      // 追加阶段
      for (let i = 1; i <= afterMain; i++) {
        if (this.stopAll) break;

        Log.info(`追加广告 ${i}/${afterMain}`);
        const cAd = await this.getAdInfo(taskKey);
        if (!cAd) break;
        Log.ad(cAd.title);

        const cWatch = Tool.randomCoord(HUMAN_CONFIG.CONTINUE_WATCH_MIN, HUMAN_CONFIG.CONTINUE_WATCH_MAX);
        Log.info(`  观看 ${cWatch}秒...`);

        await HumanSim.adInteract(cAd, true);
        await Tool.sleep(cWatch * 1000);

        // 追加广告的额外停留短一些
        const extra = Tool.randomCoord(10, 20);
        await Tool.sleep(extra * 1000);

        const cRes = await this.submitReport(cAd.creativeId, cAd.llsid, taskKey, cAd, true);
        if (cRes.success) {
          totalReward += cRes.reward;
          Log.reward(`  追加完成 | +${cRes.reward}金币`);

          // 追加之间休息 20-60 秒
          if (i < afterMain) {
            const rest = Tool.randomCoord(20, 60);
            Log.sleep(rest, "追加间隔");
            await Tool.sleep(rest * 1000);
          }
        } else break;
      }

      // ★ 不追加阶段（模拟人有时候不点追加）
      if (afterBreak > 0 && !this.stopAll) {
        Log.info(`切换到不追加模式（${afterBreak}次）`);

        for (let i = 1; i <= afterBreak; i++) {
          if (this.stopAll) break;

          // 休息一会儿
          const rest = Tool.randomCoord(60, 150);
          Log.sleep(rest, "不追加前休息");
          await Tool.sleep(rest * 1000);

          Log.info(`不追加 ${i}/${afterBreak}`);
          const nAd = await this.getAdInfo(taskKey);
          if (!nAd) break;
          Log.ad(nAd.title);

          const nWatch = Tool.randomCoord(HUMAN_CONFIG.WATCH_MIN, HUMAN_CONFIG.WATCH_MAX);
          Log.info(`  观看 ${nWatch}秒...`);

          await HumanSim.adInteract(nAd, true);
          await Tool.sleep(nWatch * 1000);
          await HumanSim.extraStay("看完停留");

          const nRes = await this.submitReport(nAd.creativeId, nAd.llsid, taskKey, nAd, true);
          if (nRes.success) {
            totalReward += nRes.reward;
            Log.reward(`  完成 | +${nRes.reward}金币`);
          } else break;
        }
      }
    }

    Log.reward(`【${task.name}】本轮合计 | +${totalReward}金币 | 累计: ${this.taskStats[taskKey].reward}金币`);
    return { success: true, reward: totalReward };
  }

  // ============ 搜索广告 ★拟人化 ============
  async runSearchTask() {
    const taskKey = "search";
    const task = this.taskConfig[taskKey];
    if (this.taskLimit[taskKey] || this.stopAll) return { success: false };

    Log.subTitle(`执行【${task.name}】`);
    const adInfo = await this.getAdInfo(taskKey);
    if (!adInfo) { Log.warn(`广告获取失败，跳过`); return { success: false }; }

    Log.ad(adInfo.title);
    Log.info(`预计: ${adInfo.expectedCoin}金币${this.buildRewardTags(adInfo)}`);

    const watchTime = Tool.randomCoord(HUMAN_CONFIG.WATCH_MIN, HUMAN_CONFIG.WATCH_MAX);
    Log.info(`观看 ${watchTime}秒...`);

    await HumanSim.adInteract(adInfo);
    await Tool.sleep(watchTime * 1000);
    await HumanSim.extraStay("看完停留");

    const res = await this.submitReport(adInfo.creativeId, adInfo.llsid, taskKey, adInfo);
    if (res.success) {
      Log.reward(`完成 | +${res.reward}金币 | 累计: ${this.taskStats[taskKey].reward}金币`);
    }
    return res;
  }

  // ============ 精彩直播 ============
  async _liveGetAdTask(taskConfig, refreshTimes = 1) {
    const clientKey = this.platform.adClientKey;
    const earnCoinPath = this.platform.type === "NEBULA" ? "/rest/nebula/fanstop/earnCoin" : "/rest/n/fanstop/earnCoin";
    const maxRetries = 2;
    const maxPages = 3;
    const h5ExtParams = Array.from({ length: 96 }, () => Math.floor(Math.random() * 256).toString(16).padStart(2, '0')).join('');
    const neoParamsObj = {
      pageId: taskConfig.pageId, subPageId: taskConfig.subPageId, posId: 0, businessId: taskConfig.businessId,
      extParams: h5ExtParams,
      customData: { exitInfo: { toastDesc: null, toastImgUrl: null } },
      pendantType: 1, displayType: 1, singlePageId: 100011291, singleSubPageId: 100011292,
      channel: 0, countdownReport: true, themeType: 0, mixedAd: false, fullMixed: false,
      autoReport: true, fromTaskCenter: true, searchInspireSchemeInfo: null, amount: 0, slideNeoInfo: null
    };
    const neoParamsBase64 = Buffer.from(JSON.stringify(neoParamsObj)).toString('base64').replace(/=+$/, '');

    for (let attempt = 1; attempt <= maxRetries; attempt++) {
      let pcursor = "";
      for (let page = 1; page <= maxPages; page++) {
        const formObj = {
          awardType: "2", pcursor: pcursor, refreshTimes: String(refreshTimes), recoReportContext: "",
          neoParams: neoParamsBase64, requestSceneType: String(taskConfig.requestSceneType),
          videoModelCrowdTag: "", os: "android", cs: "false", client_key: clientKey,
          "kuaishou.api_st": this.apiSt, uQaTag: "1%23%23DP%3Anull%23ecBl%3A00%23ecPp%3A--%23cmNt%3A11"
        };
        const postDataStr = Object.entries(formObj).map(([k, v]) => k + "=" + encodeURIComponent(v)).join("&");
        const requestData = this.queryBase + "&" + postDataStr;
        const nsSign = await Sign.getNsSign({ urlpath: earnCoinPath, reqdata: requestData, salt: this.salt, cookie: this.cookie, remark: this.remark }, this.platform.type);
        if (!nsSign) return null;
        const earnCoinUrl = "https://api.e.kuaishou.com" + earnCoinPath + "?" + this.queryBase + "&sig=" + nsSign.sig + "&__NS_sig3=" + nsSign.__NS_sig3 + "&__NS_xfalcon=" + (nsSign.__NS_xfalcon || "") + "&__NStokensig=" + nsSign.__NStokensig;
        const { body } = await Tool.request({
          method: "POST", url: earnCoinUrl,
          headers: {
            Cookie: this.cookie, "User-Agent": "kwai-android aegon/4.41.0",
            "Content-Type": "application/x-www-form-urlencoded",
            "X-REQUESTID": String(Date.now()) + String(Math.floor(Math.random() * 100000)).padStart(5, '0'),
            "page-code": "LIVE_WATCH", Host: "api.e.kuaishou.com", Connection: "keep-alive"
          },
          body: postDataStr, timeout: 5000
        }, this.proxy);

        if (body && body.result === 1 && body.feeds && body.feeds.length > 0) {
          const validAds = [];
          for (let feed of body.feeds) {
            let cid = feed.creativeId || (feed.ad && feed.ad.creativeId) || (feed.adInfo && feed.adInfo.creativeId);
            if (cid) {
              const adObj = feed.ad || feed.adInfo || {};
              const adId = adObj.adId || adObj.sourceId || adObj.id || "";
              const llsid = feed.llsid || (adObj && adObj.llsid) || "";
              let liveStreamId = null, inspireTaskId = "", adExtInfo = "", jingleBellId = "";
              let feedNeoParamsBase64 = "", neoExtParams = "";
              try {
                let extDataStr = adObj.extData || feed.extData || "";
                if (extDataStr) {
                  const extData = JSON.parse(extDataStr);
                  liveStreamId = extData.liveStreamId;
                  inspireTaskId = extData.inspireTaskId || extData.taskId || "";
                  jingleBellId = extData.jingleBellId || "";
                  adExtInfo = extDataStr;
                }
              } catch (e) { }
              if (this.platform.type === "NEBULA") {
                try {
                  if (adObj.adExtInfo && typeof adObj.adExtInfo === 'string' && !adObj.adExtInfo.startsWith('{')) adExtInfo = adObj.adExtInfo;
                  else if (feed.adExtInfo && typeof feed.adExtInfo === 'string' && !feed.adExtInfo.startsWith('{')) adExtInfo = feed.adExtInfo;
                  else if (adObj.adDataV2 && adObj.adDataV2.inspireAdInfo && adObj.adDataV2.inspireAdInfo.adExtInfo) adExtInfo = adObj.adDataV2.inspireAdInfo.adExtInfo;
                  if (adObj.adDataV2 && adObj.adDataV2.inspireAdInfo && adObj.adDataV2.inspireAdInfo.neoParams) {
                    feedNeoParamsBase64 = adObj.adDataV2.inspireAdInfo.neoParams;
                    const neoObj = JSON.parse(Buffer.from(feedNeoParamsBase64, 'base64').toString('utf8'));
                    neoExtParams = neoObj.extParams || "";
                  }
                } catch (e) { }
              }
              const feedId = liveStreamId ? String(liveStreamId) : (feed.photoId || "未知feedId");
              let materialTime = 30;
              try {
                let ext = adObj.extData || adObj.adExtInfo || "{}";
                if (typeof ext === "string") ext = JSON.parse(ext);
                materialTime = parseInt(ext.materialTime || adObj.materialTime || feed.materialTime) || 30;
              } catch (e) { }
              let expectedCoins = 0;
              try {
                let inspireInfo = feed.liveInspireAwardInfo || (adObj && adObj.liveInspireAwardInfo);
                if (inspireInfo && inspireInfo.enableLiveInspireAwardCoinMultiple === true && inspireInfo.liveInspireAwardCoinAmount > 0) {
                  expectedCoins = inspireInfo.liveInspireAwardCoinAmount;
                } else {
                  let extD = adObj.extData || adObj.adExtInfo || "{}";
                  if (typeof extD === "string") extD = JSON.parse(extD);
                  expectedCoins = parseInt(extD.awardCoin || extD.coinAmount) || 0;
                }
              } catch (e) { }
              validAds.push({
                creativeId: cid, feedId, llsid: String(llsid), adExtInfo, materialTime,
                inspireTaskId, adId, jingleBellId, expectedCoins,
                neoParamsBase64: feedNeoParamsBase64 || neoParamsBase64,
                neoExtParams, h5ExtParams,
                adCaption: adObj.caption || adObj.adTitle || "",
                appName: adObj.appName || adObj.adTitle || "",
                isLiveAd: !!liveStreamId
              });
            }
          }
          if (validAds.length > 0) return validAds;
        }
        const nextCursor = body && body.pcursor;
        pcursor = (nextCursor && nextCursor !== "") ? nextCursor : "";
      }
      if (attempt < maxRetries) {
        Log.warn(`精彩直播 第${attempt}次刷新广告池失败，重试...`);
      }
    }
    return null;
  }

  async _liveStartTask(adTask, taskConfig) {
    const clientKey = this.platform.adClientKey;
    const neoParamsBase64 = adTask.neoParamsBase64;
    const formObj = {
      pageId: "0", subPageId: "0", neoStatus: "1",
      neoParams: neoParamsBase64, h5NeoParams: neoParamsBase64,
      liveStreamId: adTask.feedId, feedId: adTask.feedId, llsid: adTask.llsid,
      creativeId: adTask.creativeId, taskType: String(taskConfig.taskType),
      videoModelCrowdTag: "", os: "android", cs: "false",
      client_key: clientKey, "kuaishou.api_st": this.apiSt,
      uQaTag: "1%23%23DP%3Anull%23ecBl%3A00%23ecPp%3A--%23cmNt%3A11"
    };
    const postDataStr = Object.entries(formObj).map(([k, v]) => k + "=" + encodeURIComponent(v)).join("&");
    const requestData = this.queryBase + "&" + postDataStr;
    const nsSign = await Sign.getNsSign({ urlpath: "/rest/r/neo/summary", reqdata: requestData, salt: this.salt, cookie: this.cookie, remark: this.remark }, this.platform.type);
    if (!nsSign) return false;
    const initUrl = "https://api.e.kuaishou.com/rest/r/neo/summary?" + this.queryBase + "&sig=" + nsSign.sig + "&__NS_sig3=" + nsSign.__NS_sig3 + "&__NS_xfalcon=" + (nsSign.__NS_xfalcon || "") + "&__NStokensig=" + nsSign.__NStokensig;
    const { body } = await Tool.request({
      method: "POST", url: initUrl,
      headers: {
        Cookie: this.cookie, "User-Agent": "kwai-android aegon/4.41.0",
        "Content-Type": "application/x-www-form-urlencoded",
        "X-REQUESTID": String(Date.now()) + String(Math.floor(Math.random() * 100000)).padStart(5, '0'),
        "page-code": "LIVE_WATCH", Host: "api.e.kuaishou.com", Connection: "keep-alive"
      },
      body: postDataStr, timeout: 10000
    }, this.proxy);
    if (body && body.result === 1) {
      if (this.platform.type === "NEBULA" && body.data && (body.data.taskFinished || body.data.currentTaskFinished)) {
        Log.warn(`精彩直播 当天任务已完成`);
        return "finished";
      }
      return true;
    }
    return false;
  }

  async _liveReportTask(adTask, taskConfig) {
    const clientKey = this.platform.adClientKey;
    const nowMs = Date.now();
    const startTime = nowMs - adTask.materialTime * 1000;
    const endTime = nowMs;
    const sessionId = "adNeo-" + this.userId + "-" + taskConfig.subPageId + "-" + startTime;
    let bizStrObj;
    if (this.platform.type === "NEBULA") {
      const extInfoObj = { businessId: taskConfig.businessId, extParams: adTask.neoExtParams || "", pageId: taskConfig.pageId, subPageId: taskConfig.subPageId };
      bizStrObj = {
        businessId: taskConfig.businessId, endTime, extParams: adTask.h5ExtParams || "",
        mediaScene: "live",
        neoInfos: [{
          creativeId: Number(adTask.creativeId),
          extInfo: Buffer.from(JSON.stringify(extInfoObj)).toString('base64').replace(/=+$/, ''),
          feedId: adTask.feedId, llsid: Number(adTask.llsid),
          adExtInfo: adTask.adExtInfo || "", materialTime: 0, watchAdTime: 30000,
          requestSceneType: taskConfig.requestSceneType, taskType: taskConfig.taskType,
          watchExpId: "", watchStage: 0
        }],
        pageId: taskConfig.pageId, posId: taskConfig.posId, reportType: 0,
        sessionId, startTime, subPageId: taskConfig.subPageId
      };
    } else {
      const extInfoObj = { businessId: taskConfig.businessId, extParams: "", pageId: taskConfig.pageId, subPageId: taskConfig.subPageId, posId: taskConfig.posId, adId: adTask.adId, creativeId: adTask.creativeId, feedId: adTask.feedId, inspireTaskId: String(adTask.inspireTaskId || ""), jingleBellId: adTask.jingleBellId || "", materialTime: adTask.materialTime, watchAdTime: adTask.materialTime };
      bizStrObj = {
        businessId: taskConfig.businessId, endTime, extParams: "",
        mediaScene: "live",
        neoInfos: [{
          adId: adTask.adId, creativeId: adTask.creativeId,
          extInfo: Buffer.from(JSON.stringify(extInfoObj)).toString('base64').replace(/=+$/, ''),
          feedId: adTask.feedId, llsid: adTask.llsid,
          adExtInfo: adTask.adExtInfo || "", inflow: true,
          materialTime: adTask.materialTime, watchAdTime: adTask.materialTime,
          requestSceneType: taskConfig.requestSceneType, taskType: taskConfig.taskType,
          watchExpId: "", watchStage: 0, inspireTaskId: String(adTask.inspireTaskId || "")
        }],
        pageId: taskConfig.pageId, posId: taskConfig.posId, reportType: 0,
        sessionId, startTime, subPageId: taskConfig.subPageId
      };
    }
    const postFormObj = {
      bizStr: JSON.stringify(bizStrObj), cs: "false", client_key: clientKey,
      videoModelCrowdTag: "", os: "android", "kuaishou.api_st": this.apiSt,
      uQaTag: "1%23%23DP%3Anull%23ecBl%3A00%23ecPp%3A--%23cmNt%3A11"
    };
    const postDataStr = Object.entries(postFormObj).map(([k, v]) => k + "=" + encodeURIComponent(v)).join("&");
    const requestData = this.queryBase + "&" + postDataStr;
    const nsSign = await Sign.getNsSign({ urlpath: "/rest/r/ad/task/report", reqdata: requestData, salt: this.salt, cookie: this.cookie, remark: this.remark }, this.platform.type);
    if (!nsSign) return { success: false, amount: 0, busy: false };
    const reportUrl = "https://api.e.kuaishou.com/rest/r/ad/task/report?" + this.queryBase + "&sig=" + nsSign.sig + "&__NS_sig3=" + nsSign.__NS_sig3 + "&__NS_xfalcon=" + (nsSign.__NS_xfalcon || "") + "&__NStokensig=" + nsSign.__NStokensig;
    const { body } = await Tool.request({
      method: "POST", url: reportUrl,
      headers: {
        Cookie: this.cookie, "User-Agent": "kwai-android aegon/4.41.0",
        "Content-Type": "application/x-www-form-urlencoded",
        "X-REQUESTID": String(Date.now()) + String(Math.floor(Math.random() * 100000)).padStart(5, '0'),
        "page-code": "LIVE_WATCH", Host: "api.e.kuaishou.com", Connection: "keep-alive"
      },
      body: postDataStr, timeout: 10000
    }, this.proxy);
    if (!body) return { success: false, amount: 0, busy: false };
    if (body.result === 1) {
      const amount = (body.data && body.data.neoAmount) || 0;
      return { success: true, amount, busy: false };
    }
    const msg = body.error_msg || "";
    const isBusy = (body.result === -1 && (msg.includes("忙") || msg.includes("frequency") || msg.includes("限流")))
      || msg.includes("内部系统繁忙") || msg.includes("系统繁忙") || body.result === 500;
    if (isBusy) Log.warn(`精彩直播 上报繁忙: ${msg || "code " + body.result}`);
    else if (msg) Log.error(`精彩直播 上报失败: ${msg} (${body.result})`);
    return { success: false, amount: 0, busy: isBusy };
  }

  async runLiveTask() {
    const taskKey = "live";
    const taskConfig = this.taskConfig[taskKey];
    if (!taskConfig || this.taskLimit[taskKey] || this.stopAll) return { success: false, reward: 0 };

    Log.subTitle(`执行【${taskConfig.name}】`);
    let totalLiveCoins = 0;
    const liveAntispamMax = LIVE_CONFIG.ANTISPAM_MAX;
    let initialAdTask = null;
    let liveRefreshFails = 0;

    for (let refresh = 1; refresh <= 99; refresh++) {
      const _initAds = await this._liveGetAdTask(taskConfig);
      if (_initAds && Array.isArray(_initAds) && _initAds.length > 0) { initialAdTask = _initAds[0]; break; }
      if (_initAds && !Array.isArray(_initAds)) { initialAdTask = _initAds; break; }
      liveRefreshFails++;
      if (liveRefreshFails >= liveAntispamMax) {
        Log.error(`精彩直播 连续${liveRefreshFails}次刷新广告失败，跳过任务`);
        this.taskLimit[taskKey] = true;
        this.taskStats[taskKey].failed++;
        return { success: false, reward: 0 };
      }
      Log.warn(`精彩直播 第${liveRefreshFails}/${liveAntispamMax}次刷新失败，休息${LIVE_CONFIG.ANTISPAM_REST}分钟...`);
      await Tool.sleep(LIVE_CONFIG.ANTISPAM_REST * 60 * 1000);
    }
    if (!initialAdTask) { this.taskStats[taskKey].failed++; return { success: false, reward: 0 }; }

    if (LIVE_CONFIG.AD_DETAIL_LOG) {
      const _title = initialAdTask.adCaption || initialAdTask.appName || "";
      const _live = initialAdTask.isLiveAd ? " 直播广告" : "";
      const _coins = initialAdTask.expectedCoins ? " 预计" + initialAdTask.expectedCoins + "金币" : "";
      Log.ad(`${_title}${_live}${_coins}`);
    }

    let busyCount = 0;
    let initialSuccess = false;
    while (busyCount < liveAntispamMax) {
      const watchSec = Math.floor(Math.random() * (LIVE_CONFIG.WATCH_MAX - LIVE_CONFIG.WATCH_MIN) + LIVE_CONFIG.WATCH_MIN);
      Log.info(`精彩直播 观看 ${watchSec}秒...`);
      await Tool.sleep(watchSec * 1000);

      const initOk = await this._liveStartTask(initialAdTask, taskConfig);
      if (initOk === "finished") { this.taskLimit[taskKey] = true; break; }
      if (!initOk) { Log.error(`精彩直播 初始化观看失败`); break; }

      const { success, amount, busy } = await this._liveReportTask(initialAdTask, taskConfig);
      if (success && amount > 0) {
        totalLiveCoins += amount;
        this.taskStats[taskKey].reward += amount;
        this.taskTotalProfit += amount;
        this.userInfo.coin += amount;
        this.taskStats[taskKey].success++;
        Log.reward(`精彩直播 首条 预计[${initialAdTask.expectedCoins}]，实际[${amount}]金币`);
        initialSuccess = true;
        break;
      } else if (busy) {
        busyCount++;
        Log.warn(`精彩直播 上报繁忙 第${busyCount}/${liveAntispamMax}次，休息${LIVE_CONFIG.ANTISPAM_REST}分钟...`);
        if (busyCount >= liveAntispamMax) { Log.error(`精彩直播 连续繁忙${busyCount}次，跳过任务`); this.taskLimit[taskKey] = true; break; }
        await Tool.sleep(LIVE_CONFIG.ANTISPAM_REST * 60 * 1000);
      } else { Log.error(`精彩直播 首条上报失败`); break; }
    }
    if (!initialSuccess) { this.taskStats[taskKey].failed++; return { success: false, reward: 0 }; }

    if (!LIVE_CONFIG.APPEND_ENABLED) {
      Log.reward(`精彩直播 本次共获得 ${totalLiveCoins} 金币`);
      return { success: true, reward: totalLiveCoins };
    }

    const appendConfig = { ...taskConfig, requestSceneType: 7, taskType: 2 };
    let appendCount = 0;
    let consecutiveFailures = 0;
    busyCount = 0;
    const maxAppend = LIVE_CONFIG.APPEND_MAX || 999999;

    for (let i = 1; i <= maxAppend; i++) {
      if (this.stopAll) break;

      const _appendAds = await this._liveGetAdTask(appendConfig);
      const adTask = (_appendAds && Array.isArray(_appendAds) && _appendAds.length > 0) ? _appendAds[0] : (_appendAds && !Array.isArray(_appendAds) ? _appendAds : null);

      if (!adTask) {
        consecutiveFailures++;
        if (consecutiveFailures >= liveAntispamMax) { Log.error(`精彩直播 追加连续${consecutiveFailures}次刷新失败，跳过`); this.taskLimit[taskKey] = true; break; }
        Log.warn(`精彩直播 追加第${consecutiveFailures}/${liveAntispamMax}次刷新失败，休息${LIVE_CONFIG.ANTISPAM_REST}分钟...`);
        await Tool.sleep(LIVE_CONFIG.ANTISPAM_REST * 60 * 1000);
        continue;
      }
      consecutiveFailures = 0;

      if (LIVE_CONFIG.AD_DETAIL_LOG) {
        const _title = adTask.adCaption || adTask.appName || "";
        const _live = adTask.isLiveAd ? " 直播广告" : "";
        const _coins = adTask.expectedCoins ? " 预计" + adTask.expectedCoins + "金币" : "";
        Log.ad(`${_title}${_live}${_coins}`);
      }

      const watchSec = Math.floor(Math.random() * (LIVE_CONFIG.WATCH_MAX - LIVE_CONFIG.WATCH_MIN) + LIVE_CONFIG.WATCH_MIN);
      Log.info(`精彩直播 追加观看 ${watchSec}秒...`);
      await Tool.sleep(watchSec * 1000);

      const initOk = await this._liveStartTask(adTask, appendConfig);
      if (initOk === "finished") { this.taskLimit[taskKey] = true; break; }
      if (!initOk) { await Tool.sleep(1000, 4000); continue; }

      const { success, amount, busy } = await this._liveReportTask(adTask, appendConfig);
      if (busy) {
        busyCount++;
        Log.warn(`精彩直播 追加上报繁忙 第${busyCount}/${liveAntispamMax}次，休息${LIVE_CONFIG.ANTISPAM_REST}分钟...`);
        if (busyCount >= liveAntispamMax) { Log.error(`精彩直播 追加连续繁忙${busyCount}次，跳过`); this.taskLimit[taskKey] = true; break; }
        await Tool.sleep(LIVE_CONFIG.ANTISPAM_REST * 60 * 1000);
        continue;
      }
      busyCount = 0;
      if (success && amount > 0) {
        totalLiveCoins += amount;
        appendCount++;
        this.taskStats[taskKey].reward += amount;
        this.taskTotalProfit += amount;
        this.userInfo.coin += amount;
        this.taskStats[taskKey].success++;
        Log.reward(`精彩直播 追加(${appendCount}) 预计[${adTask.expectedCoins}]，实际[${amount}]金币`);
      }
      await Tool.sleep(1000, 4000);
    }
    Log.reward(`精彩直播 本次共获得 ${totalLiveCoins} 金币`);
    return { success: true, reward: totalLiveCoins };
  }

  getNextTask() {
    const available = this.tasksToRun.filter(t => !this.taskLimit[t]);
    if (available.length === 0) {
      Log.warn(`所有任务已达今日上限，结束执行`);
      this.stopAll = true;
      return null;
    }
    const task = available[this.currentTaskIndex % available.length];
    this.currentTaskIndex++;
    return task;
  }

  // ★ 拟人化轮次执行
  async runRound(round, totalRounds) {
    if (this.stopAll) return;

    Log.info(`进度: ${Log.progress(round, totalRounds)}`);

    // 每轮跑完所有任务（不轮换），更像真人操作
    for (const taskKey of this.tasksToRun) {
      if (this.stopAll) break;
      if (this.taskLimit[taskKey]) continue;

      const method = `run${taskKey.charAt(0).toUpperCase() + taskKey.slice(1)}Task`;
      await this[method]();

      // ★ 任务之间休息 60-180 秒
      if (!this.stopAll) {
        const rest = Tool.randomCoord(HUMAN_CONFIG.REST_AFTER_TASK[0], HUMAN_CONFIG.REST_AFTER_TASK[1]);
        Log.sleep(rest, "任务间隔");
        await Tool.sleep(rest * 1000);
      }
    }

    // ★ 每 REST_INTERVAL 轮养号一次
    if (round % 2 === 0 && !this.stopAll) {
      await HumanSim.raiseVideoBrowse();
    }

    // ★ 轮次之间休息 5-15 分钟
    if (round < totalRounds && !this.stopAll) {
      // 长休息
      if (round % HUMAN_CONFIG.LONG_REST_EVERY === 0) {
        const min = Tool.randomCoord(HUMAN_CONFIG.LONG_REST_MIN, HUMAN_CONFIG.LONG_REST_MAX);
        Log.sleep(min * 60, "长休息");
        await Tool.sleep(min * 60 * 1000);
      } else {
        const rest = Tool.randomCoord(HUMAN_CONFIG.REST_AFTER_ROUND[0], HUMAN_CONFIG.REST_AFTER_ROUND[1]);
        Log.sleep(rest, "轮次间隔");
        await Tool.sleep(rest * 1000);
      }
    }
  }

  async run() {
    const startTime = Date.now();
    Log.accountHeader(this.index, this.total, this.remark, this.platform.name);

    await this.initIP();
    if (this.stopAll) return this.buildResult(false, 0, startTime);

    await this.getUserInfo();
    if (this.stopAll) return this.buildResult(false, 0, startTime);

    // 打印配置
    Log.info(`总轮数: ${GLOBAL_CONFIG.TOTAL_ROUNDS} | 任务: ${TASK_CONFIG.names}`);
    Log.info(`观看时长: ${HUMAN_CONFIG.WATCH_MIN}-${HUMAN_CONFIG.WATCH_MAX}秒 + 额外${HUMAN_CONFIG.WATCH_EXTRA_MIN}-${HUMAN_CONFIG.WATCH_EXTRA_MAX}秒`);
    Log.info(`追加策略: ${HUMAN_CONFIG.CONTINUE_AFTER_MAIN}次追加 + ${HUMAN_CONFIG.CONTINUE_AFTER_BREAK}次不追加`);
    Log.info(`休息: 任务间${HUMAN_CONFIG.REST_AFTER_TASK[0]}-${HUMAN_CONFIG.REST_AFTER_TASK[1]}秒 | 轮次间${HUMAN_CONFIG.REST_AFTER_ROUND[0]}-${HUMAN_CONFIG.REST_AFTER_ROUND[1]}秒`);

    for (let round = 1; round <= GLOBAL_CONFIG.TOTAL_ROUNDS && !this.stopAll; round++) {
      await this.runRound(round, GLOBAL_CONFIG.TOTAL_ROUNDS);
    }

    return this.buildResult(true, this.taskTotalProfit, startTime);
  }

  buildResult(success, totalReward, startTime) {
    return {
      index: this.index, remark: this.remark, platform: this.platform.name,
      success, totalReward, finalCoin: this.userInfo.coin,
      useTime: Log.formatTime(Date.now() - startTime)
    };
  }
}

// ===================== 10. 账号解析与并发控制 =====================
function parseAccounts() {
  const accounts = [];
  const exists = new Set();
  let index = 1;
  const envStr = process.env.ksck || process.env.KSCK || "";

  envStr.split("\n").forEach(line => {
    line = line.trim();
    if (!line || exists.has(line)) return;
    const match = line.match(/^([^#]*)#(.*)#([^#]*)#?([^#]*)$/);
    if (!match) return;
    const remark = match[1].trim() || `账号${index}`;
    const cookie = match[2].trim();
    const salt = match[3].trim();
    let proxy = match[4]?.trim() || null;
    if (!cookie || !salt) return;
    if (proxy && proxy.includes("|")) {
      const [host, port, user, pwd] = proxy.split("|");
      proxy = `socks5://${user}:${pwd}@${host}:${port}`;
    }
    if (proxy && !/^socks5:\/\//i.test(proxy)) proxy = null;
    const kpn = cookie.match(/kpn=([^;]+)/)?.[1]?.toUpperCase() || "NEBULA";
    const platform = kpn === "KUAISHOU" ? Platform.KUAISHOU : Platform.NEBULA;
    accounts.push({ index: index++, remark, cookie, salt, proxy, platform });
    exists.add(line);
  });
  Log.success(`加载完成 | 共${accounts.length}个有效账号`);
  return accounts;
}

async function runConcurrent(tasks, concurrency, handler) {
  const results = [];
  const executing = new Set();
  for (const task of tasks) {
    const p = Promise.resolve().then(() => handler(task));
    results.push(p);
    executing.add(p);
    p.then(() => executing.delete(p)).catch(() => executing.delete(p));
    if (executing.size >= concurrency) await Promise.race(executing);
  }
  return Promise.all(results);
}

// ===================== 11. 主函数 =====================
async function main() {
  Log.banner();
  const accounts = parseAccounts();
  if (accounts.length === 0) {
    Log.error(`未找到有效账号，请检查环境变量ksck配置`);
    return;
  }

  Log.title("拟人化配置");
  console.log(`  观看时长:     ${HUMAN_CONFIG.WATCH_MIN}-${HUMAN_CONFIG.WATCH_MAX} 秒`);
  console.log(`  额外停留:     ${HUMAN_CONFIG.WATCH_EXTRA_MIN}-${HUMAN_CONFIG.WATCH_EXTRA_MAX} 秒`);
  console.log(`  追加策略:     ${HUMAN_CONFIG.CONTINUE_AFTER_MAIN} 次追加 → ${HUMAN_CONFIG.CONTINUE_AFTER_BREAK} 次不追加`);
  console.log(`  任务间隔:     ${HUMAN_CONFIG.REST_AFTER_TASK[0]}-${HUMAN_CONFIG.REST_AFTER_TASK[1]} 秒`);
  console.log(`  轮次间隔:     ${HUMAN_CONFIG.REST_AFTER_ROUND[0]}-${HUMAN_CONFIG.REST_AFTER_ROUND[1]} 秒`);
  console.log(`  长休息:       每 ${HUMAN_CONFIG.LONG_REST_EVERY} 轮 ${HUMAN_CONFIG.LONG_REST_MIN}-${HUMAN_CONFIG.LONG_REST_MAX} 分钟`);
  console.log(`  总轮数:       ${GLOBAL_CONFIG.TOTAL_ROUNDS} 轮`);

  const results = await runConcurrent(accounts, GLOBAL_CONFIG.CONCURRENCY, async (opts) => {
    const account = new KuaishouAccount(opts);
    return await account.run();
  });

  Log.summaryTable(results);
  Log.success(`全部执行完成`);
}

main().catch(e => {
  Log.error(`脚本异常: ${e.message}`);
  process.exit(1);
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