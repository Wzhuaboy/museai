// meituan_ck.js - QX 抓美团 CK，点通知复制到剪贴板
// 配合 iOS 快捷指令「复制美团CK」使用
// 抓包规则（QX 重写）：
// ^https://(.*\.)?meituan\.com/ url script-request-header <本文件 URL>
//
// 原理：美团 App 请求头里带 token（登录态）和 csecuuid（设备 uuid）。
// userid 不在视频接口的请求里，脚本会从所有美团请求的请求头、URL 参数、
// 请求体（JSON）里找 userId/userid，找到就一起拼进复制内容；
// 找不到就用 1 代替——青龙脚本里 uid 只是账号备注名，不发给美团服务器，
// 单账号用 1 完全不影响跑。以后想换成真实 userid，把青龙 MT_ACCOUNTS 里
// 的 1 改成真实 userid 就行。
// 复制内容是青龙 MT_ACCOUNTS 一行：主号|token|userid|uuid|
// 直接粘到青龙环境变量 MT_ACCOUNTS 就能跑。
// 打开美团 App（进一次视频页）就能触发。
// 不同请求带不同字段，脚本用 $prefs 跨请求累积拼齐。

function getHeader(headers, name) {
  if (!headers) return '';
  var keys = Object.keys(headers);
  for (var i = 0; i < keys.length; i++) {
    if (keys[i].toLowerCase() === name.toLowerCase()) return headers[keys[i]] || '';
  }
  return '';
}

function getQuery(url, name) {
  if (!url) return '';
  var m = url.match(new RegExp('[?&]' + name + '=([^&]+)'));
  return m ? decodeURIComponent(m[1]) : '';
}

var token = '', uuid = '', userid = '';
try {
  if (typeof $request !== 'undefined' && $request) {
    var h = $request.headers || {};
    // 1. 请求头
    token = getHeader(h, 'token');
    uuid = getHeader(h, 'csecuuid') || getHeader(h, 'uuid');
    userid = getHeader(h, 'userId') || getHeader(h, 'userid') || getHeader(h, 'user-id');
    // 2. URL 参数
    if (!token) token = getQuery($request.url, 'token');
    if (!uuid) uuid = getQuery($request.url, 'uuid') || getQuery($request.url, 'csecuuid');
    if (!userid) userid = getQuery($request.url, 'userId') || getQuery($request.url, 'userid');
    // 3. 请求体（JSON）
    var body = $request.body || '';
    if (body && (body.charAt(0) === '{' || body.charAt(0) === '[')) {
      try {
        var j = JSON.parse(body);
        if (j && typeof j === 'object') {
          if (!uuid && j.uuid) uuid = String(j.uuid);
          if (!userid && (j.userId || j.userid)) userid = String(j.userId || j.userid);
          if (!token && j.token) token = String(j.token);
        }
      } catch (e) {}
    }
  }
} catch (e) {}

// 跨请求累积
var savedToken = $prefs.valueForKey('mt_ck_token') || '';
var savedUuid = $prefs.valueForKey('mt_ck_uuid') || '';
var savedUserid = $prefs.valueForKey('mt_ck_userid') || '';
if (token) savedToken = token;
if (uuid) savedUuid = uuid;
if (userid) savedUserid = userid;
$prefs.setValueForKey(savedToken, 'mt_ck_token');
$prefs.setValueForKey(savedUuid, 'mt_ck_uuid');
$prefs.setValueForKey(savedUserid, 'mt_ck_userid');

if (savedToken && savedUuid) {
  var uidForCopy = savedUserid || '1';
  var copyText = '主号|' + savedToken + '|' + uidForCopy + '|' + savedUuid + '|';
  var now = Date.now();
  var lastTime = parseInt($prefs.valueForKey('mt_ck_last_notify') || '0', 10);
  var lastVal = $prefs.valueForKey('mt_ck_last_value') || '';
  // 复制内容变了立即通知；没变则 30 秒内只通知一次。
  if (copyText !== lastVal || now - lastTime > 30000) {
    $prefs.setValueForKey(String(now), 'mt_ck_last_notify');
    $prefs.setValueForKey(copyText, 'mt_ck_last_value');
    var url = 'shortcuts://run-shortcut?name=' + encodeURIComponent('复制美团CK') + '&input=' + encodeURIComponent(copyText);
    var detail = 'token=' + savedToken.slice(0, 12) + '…\n' +
                 'userid=' + (savedUserid || '1（未抓到，用 1 代替，不影响跑）') + '\n' +
                 'uuid=' + savedUuid;
    $notify('美团 CK 已抓到', '点一下复制，粘到青龙 MT_ACCOUNTS', detail, { 'open-url': url });
  }
} else if (savedToken || savedUuid) {
  // 只抓到一半，报一声方便定位。30 秒内只报一次。
  var now2 = Date.now();
  var lastMiss = parseInt($prefs.valueForKey('mt_ck_last_miss') || '0', 10);
  if (now2 - lastMiss > 30000) {
    $prefs.setValueForKey(String(now2), 'mt_ck_last_miss');
    $notify('美团 CK 只抓到一半', 'token/uuid 缺一个', 'token=' + (savedToken ? '有' : '无') + '，uuid=' + (savedUuid ? '有' : '无') + '。打开美团视频页再试');
  }
}

$done({});
