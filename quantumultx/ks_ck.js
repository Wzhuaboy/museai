// ks_ck.js - QX 抓快手极速版 CK，点通知复制到剪贴板
// 配合 iOS 快捷指令「复制快手CK」使用
// 抓包规则（QX 重写）：
// ^https://(.*\.)?kuaishou\.com/ url script-request-header <本文件 URL>
//
// 原理：快手极速版 App 请求头里的 Cookie 就带有 kuaishou.api_st，
// 打开 App 点一下红包/签到就能触发。抓整条 Cookie（里面含 kuaishou.api_st、did 等），
// 小飞脚本收到后自己从里面摘 api_st。通知正文显示 api_st 的值，完整 Cookie 走快捷指令复制。
// 如果规则触发了但这次请求没带 api_st，也报一声，方便判断是规则问题还是 Cookie 问题。

function getCookie(headers) {
  if (!headers) return '';
  var keys = Object.keys(headers);
  for (var i = 0; i < keys.length; i++) {
    if (keys[i].toLowerCase() === 'cookie') return headers[keys[i]] || '';
  }
  return '';
}

var cookie = '';
var reqUrl = '';
try {
  if (typeof $request !== 'undefined' && $request) {
    if ($request.headers) cookie = getCookie($request.headers);
    if ($request.url) reqUrl = $request.url;
  }
} catch (e) {}

var m = cookie.match(/kuaishou\.api_st=([^;]+)/);
if (m && m[1]) {
  var apiSt = m[1];
  var now = Date.now();
  var lastTime = parseInt($prefs.valueForKey('ks_ck_last_notify') || '0', 10);
  var lastCk = $prefs.valueForKey('ks_ck_last_value') || '';
  // CK 变了立即通知（不被 30 秒节流挡住）；CK 没变则 30 秒内只通知一次。
  if (cookie !== lastCk || now - lastTime > 30000) {
    $prefs.setValueForKey(String(now), 'ks_ck_last_notify');
    $prefs.setValueForKey(cookie, 'ks_ck_last_value');
    var url = 'shortcuts://run-shortcut?name=' + encodeURIComponent('复制快手CK') + '&input=' + encodeURIComponent(cookie);
    $notify('快手 CK 已抓到', '点一下复制到剪贴板', 'api_st=' + apiSt, { 'open-url': url });
  }
} else if (cookie && (reqUrl.indexOf('api.kuaishou.com') >= 0 || reqUrl.indexOf('nebula.kuaishou.com') >= 0)) {
  // 规则触发了，但这次请求的 Cookie 里没有 api_st，报一声方便定位。30 秒内只报一次。
  var now2 = Date.now();
  var lastMiss = parseInt($prefs.valueForKey('ks_ck_last_miss') || '0', 10);
  if (now2 - lastMiss > 30000) {
    $prefs.setValueForKey(String(now2), 'ks_ck_last_miss');
    $notify('快手请求里没有 api_st', '规则已触发', '这次请求的 Cookie 里没有 kuaishou.api_st，换个页面（红包/签到）再试');
  }
}

$done({});
