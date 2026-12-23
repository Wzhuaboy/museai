var all = '';
try {
  var h = $request.headers || {};
  Object.keys(h).forEach(function (k) { all += k + ': ' + h[k] + '\n'; });
} catch (e) {}
all += '\n' + ($request.url || '');

function pick(name) {
  var m = all.match(new RegExp(name + '=([^;\\s&]+)'));
  return m ? name + '=' + m[1] : '';
}

var token = pick('PDDAccessToken');
var uid = pick('pdd_user_id');
var tube = pick('tubetoken');

if (token && uid) {
  var pddCookie = token + ';' + uid + ';' + (tube ? tube + ';' : '');
  var old = $prefs.valueForKey('PDD_COOKIE_QX');
  if (old !== pddCookie) {
    $prefs.setValueForKey(pddCookie, 'PDD_COOKIE_QX');
    $notify('拼多多Cookie已拿到', '点一下这条通知就复制好了', '直接去青龙 PDD_COOKIE 粘贴', { 'update-pasteboard': pddCookie });
  }
} else {
  console.log('[PDD Cookie] no token/uid in ' + ($request.url || ''));
}

$done({});
