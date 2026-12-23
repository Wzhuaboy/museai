function getCookie(headers) {
  if (!headers) return '';
  var keys = Object.keys(headers);
  for (var i = 0; i < keys.length; i++) {
    if (keys[i].toLowerCase() === 'cookie') return headers[keys[i]] || '';
  }
  return '';
}

var cookie = getCookie($request.headers);
var token = cookie.match(/PDDAccessToken=[^;]+/);
var uid = cookie.match(/pdd_user_id=[^;]+/);
var tube = cookie.match(/tubetoken=[^;]+/);

if (token && uid) {
  var pddCookie = token[0] + ';' + uid[0] + ';' + (tube ? tube[0] + ';' : '');
  var old = $prefs.valueForKey('PDD_COOKIE_QX');
  if (old !== pddCookie) {
    $prefs.setValueForKey(pddCookie, 'PDD_COOKIE_QX');
    $notify('拼多多Cookie已拿到', '点一下这条通知就复制好了', '直接去青龙 PDD_COOKIE 粘贴', { 'update-pasteboard': pddCookie });
  }
} else {
  console.log('[PDD Cookie] no PDDAccessToken/pdd_user_id in this request');
}

$done({});
