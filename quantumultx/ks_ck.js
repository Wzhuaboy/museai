// ks_ck.js - QX 抓快手极速版 CK，点通知复制到剪贴板
// 配合 iOS 快捷指令「复制快手CK」使用
// 抓包规则（QX 重写），都要加：
// ^https://api\.kuaishou\.com/ url script-request-header <本文件 URL>
// ^https://nebula\.kuaishou\.com/ url script-request-header <本文件 URL>
//
// 原理：同百度 CK——快手极速版 App 请求头里的 Cookie 就带有 kuaishou.api_st，
// 打开 App 点一下红包/签到就能触发。只取整条 Cookie（里面含 kuaishou.api_st、did 等），
// 小飞脚本收到后自己从里面摘 api_st。

function getCookie(headers) {
  if (!headers) return '';
  var keys = Object.keys(headers);
  for (var i = 0; i < keys.length; i++) {
    if (keys[i].toLowerCase() === 'cookie') return headers[keys[i]] || '';
  }
  return '';
}

var cookie = '';
try {
  if (typeof $request !== 'undefined' && $request && $request.headers) {
    cookie = getCookie($request.headers);
  }
} catch (e) {}

if (cookie && cookie.indexOf('kuaishou.api_st=') >= 0) {
  var now = Date.now();
  var lastTime = parseInt($prefs.valueForKey('ks_ck_last_notify') || '0', 10);
  var lastCk = $prefs.valueForKey('ks_ck_last_value') || '';
  // CK 变了立即通知（不被 30 秒节流挡住）；CK 没变则 30 秒内只通知一次。
  if (cookie !== lastCk || now - lastTime > 30000) {
    $prefs.setValueForKey(String(now), 'ks_ck_last_notify');
    $prefs.setValueForKey(cookie, 'ks_ck_last_value');
    var url = 'shortcuts://run-shortcut?name=' + encodeURIComponent('复制快手CK') + '&input=' + encodeURIComponent(cookie);
    $notify('快手 CK 已抓到', '点一下复制到剪贴板', '再在后面拼 #salt 填到青龙 ksck', { 'open-url': url });
  }
}

$done({});
