// eleme_ck.js - QX 抓饿了么 / 淘宝闪购 CK，点通知复制到剪贴板
// 配合 iOS 快捷指令「复制饿了么CK」使用
// 抓包规则见 quantumultx/eleme_ck.conf（已覆盖 sp.ele.me / tb.ele.me /
// waimai-guide.ele.me / acs.ele.me，请求头+响应头）。
//
// 2026-12-11 更新：淘宝闪购（miniapp.taobao，走 sp.ele.me / tb.ele.me）的 CK 必须带 t 参数，
// 旧版白名单没有 t，抓到的 CK 缺 t、任务脚本跑不起来。本版把闪购 CK 的全部字段都纳入白名单，
// 闪购请求缺 t 时只发警告、不复制残缺 CK。
// 原理：白名单字段拼成 CK；响应 Set-Cookie 里会下发新值（如 _m_h5_tk 刷新），合并时响应优先。

function extract(str) {
  const out = {};
  if (!str) return out;
  const fields = ['tfstk', '_nk_', '_tb_token_', 'cookie2', 'sgcookie', 't', 'unb', 'SID', 'USERID', 'UTUSER', '__ebg_uid', '__ebg_utdid', 'x5check_ele', 'track_id', 'from', 'isg', 'l', 'cna', '_m_h5_tk', 'munb'];
  for (const f of fields) {
    const m = str.match(new RegExp('(?:^|;\\s*)' + f + '=([^;]+)'));
    if (m && m[1]) out[f] = m[1];
  }
  return out;
}

let reqFields = {};
let resFields = {};
try {
  if (typeof $request !== 'undefined' && $request && $request.headers) {
    const c = $request.headers['Cookie'] || $request.headers['cookie'] || '';
    reqFields = extract(c);
  }
} catch (e) {}
try {
  if (typeof $response !== 'undefined' && $response && $response.headers) {
    const h = $response.headers;
    let sc = h['Set-Cookie'] || h['set-cookie'] || '';
    if (Array.isArray(sc)) sc = sc.join('; ');
    resFields = extract(sc);
  }
} catch (e) {}

// 合并：响应里的新值优先（主要是 _m_h5_tk 刷新），其余用请求里的
const merged = Object.assign({}, reqFields, resFields);
const order = ['tfstk', '_nk_', '_tb_token_', 'cookie2', 'sgcookie', 't', 'unb', 'SID', 'USERID', 'UTUSER', '__ebg_uid', '__ebg_utdid', 'x5check_ele', 'track_id', 'from', 'isg', 'l', 'cna', '_m_h5_tk', 'munb'];
let ck = '';
if (merged.cookie2 && merged.SID && merged.USERID) {
  ck = order.filter((k) => merged[k]).map((k) => k + '=' + merged[k]).join('; ') + ';';
}

const reqUrl = (typeof $request !== 'undefined' && $request && $request.url) || '';
const isMiniapp = /https?:\/\/(sp|tb)\.ele\.me\//.test(reqUrl);

if (ck) {
  const now = Date.now();
  if (isMiniapp && !merged.t) {
    // 闪购请求缺 t：只警告，不复制残缺 CK（30 秒节流）
    const lastWarn = parseInt($prefs.valueForKey('elm_ck_last_warn') || '0', 10);
    if (now - lastWarn > 30000) {
      $prefs.setValueForKey(String(now), 'elm_ck_last_warn');
      $notify('闪购 CK 缺少 t 参数', '这条请求没带 t，未复制；进淘宝闪购再触发一次', ck, {});
    }
  } else {
    const lastTime = parseInt($prefs.valueForKey('elm_ck_last_notify') || '0', 10);
    const lastCk = $prefs.valueForKey('elm_ck_last_value') || '';
    // CK 变了立即通知（不被 30 秒节流挡住）；CK 没变则 30 秒内只通知一次。
    if (ck !== lastCk || now - lastTime > 30000) {
      $prefs.setValueForKey(String(now), 'elm_ck_last_notify');
      $prefs.setValueForKey(ck, 'elm_ck_last_value');
      const url = 'shortcuts://run-shortcut?name=' + encodeURIComponent('复制饿了么CK') + '&input=' + encodeURIComponent(ck);
      $notify('饿了么 CK 已抓到', '点一下复制到剪贴板', ck, { 'open-url': url });
    }
  }
}

$done({});
