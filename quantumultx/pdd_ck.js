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
  var ck = token + ';' + uid + ';' + (tube ? tube + ';' : '');
  var old = $prefs.valueForKey('PDD_COOKIE_QX');
  if (old !== ck) {
    $prefs.setValueForKey(ck, 'PDD_COOKIE_QX');
    var url = 'shortcuts://run-shortcut?name=' + encodeURIComponent('复制拼多多CK') + '&input=' + encodeURIComponent(ck);
    $notify('拼多多 CK 已抓到', '点一下复制到剪贴板', uid, { 'open-url': url });
  }
}

$done({});
