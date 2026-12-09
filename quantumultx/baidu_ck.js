// baidu_ck.js - QX 抓百度 CK，点通知复制到剪贴板
// 配合 iOS 快捷指令「复制百度CK」使用
// 抓包规则（QX 重写），都要加：
// ^https://shopping\.baidu\.com/ url script-request-header <本文件 URL>
// ^https://m\.baidu\.com/ url script-request-header <本文件 URL>
// ^https://passport\.baidu\.com/ url script-response-header <本文件 URL>
// ^https://wappass\.baidu\.com/ url script-response-header <本文件 URL>
//
// 原理：同网易云 CK——App 请求头里的 Cookie 是当前用的；
// 服务器会在响应里用 Set-Cookie 下发新的 BDUSS，App 收到后才更新，
// 所以只抓请求头可能抓到旧 CK。这版同时抓请求头和响应头，优先取响应 Set-Cookie 里的新 CK。
// 百度推荐官脚本只要 cookie 里有 BDUSS 就能跑，只取 BDUSS、BAIDUID、STOKEN 三个字段。

const KEEP = ['BDUSS', 'BAIDUID', 'STOKEN'];

function pick(str) {
  if (!str) return null;
  const out = [];
  for (const kv of String(str).split(';')) {
    const i = kv.indexOf('=');
    if (i <= 0) continue;
    const k = kv.slice(0, i).trim();
    const v = kv.slice(i + 1).trim();
    if (v && KEEP.indexOf(k) >= 0) out.push(k + '=' + v);
  }
  if (!out.some((s) => s.indexOf('BDUSS=') === 0)) return null;
  return out.join(';') + ';';
}

let ck = '';
// 1. 优先从响应 Set-Cookie 取新 CK
try {
  if (typeof $response !== 'undefined' && $response && $response.headers) {
    const h = $response.headers;
    let sc = h['Set-Cookie'] || h['set-cookie'] || '';
    if (Array.isArray(sc)) sc = sc.join('; ');
    ck = pick(sc) || '';
  }
} catch (e) {}
// 2. 没有新 CK 时，从请求 Cookie 取当前 CK
if (!ck) {
  try {
    if (typeof $request !== 'undefined' && $request && $request.headers) {
      const c = $request.headers['Cookie'] || $request.headers['cookie'] || '';
      ck = pick(c) || '';
    }
  } catch (e) {}
}

if (ck) {
  const now = Date.now();
  const lastTime = parseInt($prefs.valueForKey('baidu_ck_last_notify') || '0', 10);
  const lastCk = $prefs.valueForKey('baidu_ck_last_value') || '';
  // CK 变了立即通知（不被 30 秒节流挡住）；CK 没变则 30 秒内只通知一次。
  if (ck !== lastCk || now - lastTime > 30000) {
    $prefs.setValueForKey(String(now), 'baidu_ck_last_notify');
    $prefs.setValueForKey(ck, 'baidu_ck_last_value');
    const url = 'shortcuts://run-shortcut?name=' + encodeURIComponent('复制百度CK') + '&input=' + encodeURIComponent(ck);
    $notify('百度 CK 已抓到', '点一下复制到剪贴板', ck, { 'open-url': url });
  }
}

$done({});
