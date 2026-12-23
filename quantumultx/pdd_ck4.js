var h = {};
try { h = $request.headers || {}; } catch (e) {}
var keys = Object.keys(h);
var all = keys.map(function (k) { return k + ': ' + h[k]; }).join('\n') + '\n' + ($request.url || '');

function pickVal(name) {
  var m = all.match(new RegExp(name + '=([^;\\s&]+)'));
  return m ? m[1] : '';
}

var tokenVal = pickVal('PDDAccessToken') || pickVal('AccessToken') || pickVal('access_token');
var uidVal = pickVal('pdd_user_id') || pickVal('pdduid');
var tubeVal = pickVal('tubetoken');

if (tokenVal && uidVal) {
  var ck = 'PDDAccessToken=' + tokenVal + ';pdd_user_id=' + uidVal + ';' + (tubeVal ? 'tubetoken=' + tubeVal + ';' : '');
  var old = $prefs.valueForKey('PDD_COOKIE_QX');
  if (old !== ck) {
    $prefs.setValueForKey(ck, 'PDD_COOKIE_QX');
    var url = 'shortcuts://run-shortcut?name=' + encodeURIComponent('复制拼多多CK') + '&input=' + encodeURIComponent(ck);
    $notify('拼多多 CK 已抓到', '点一下复制到剪贴板', 'pdd_user_id=' + uidVal, { 'open-url': url });
  }
} else if (uidVal) {
  var interesting = keys.filter(function (k) { return /token|cookie|access|auth|session/i.test(k); });
  $notify('拼多多调试2', interesting.join(', ') || '无相关字段', '共' + keys.length + '个字段');
}

$done({});
