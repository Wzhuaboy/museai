var h = {};
try { h = $request.headers || {}; } catch (e) {}
var keys = Object.keys(h);
function headerVal(name) {
  for (var i = 0; i < keys.length; i++) {
    if (keys[i].toLowerCase() === name.toLowerCase()) return h[keys[i]] || '';
  }
  return '';
}
var all = keys.map(function (k) { return k + ': ' + h[k]; }).join('\n') + '\n' + ($request.url || '');
function pickVal(name) {
  var m = all.match(new RegExp(name + '=([^;\\s&]+)'));
  return m ? m[1] : '';
}

var tokenVal = pickVal('PDDAccessToken') || headerVal('AccessToken') || pickVal('access_token');
var uidVal = pickVal('pdd_user_id') || pickVal('pdduid');
var tubeVal = pickVal('tubetoken');
var verifyVal = headerVal('verifyauthtoken') || pickVal('verifyauthtoken');

if (tokenVal && uidVal) {
  var ck = 'PDDAccessToken=' + tokenVal + ';pdd_user_id=' + uidVal + ';' + (tubeVal ? 'tubetoken=' + tubeVal + ';' : '') + (verifyVal ? 'verifyauthtoken=' + verifyVal + ';' : '');
  var old = $prefs.valueForKey('PDD_COOKIE_QX');
  if (old !== ck) {
    $prefs.setValueForKey(ck, 'PDD_COOKIE_QX');
    var url = 'shortcuts://run-shortcut?name=' + encodeURIComponent('复制拼多多CK') + '&input=' + encodeURIComponent(ck);
    $notify('拼多多 CK 已抓到', '点一下复制到剪贴板', 'pdd_user_id=' + uidVal + ' verify=' + (verifyVal ? '有' : '无'), { 'open-url': url });
  }
}

$done({});
