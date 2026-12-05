// doc88-vip-test.js - 道客阅读会员接口重写测试
// 目标: POST https://www.doc88.com/api/index2.0.php act=get_member_info
// 这个接口所有 act 共用同一个 URL, 脚本只改含 member_info.is_vip 的返回, 其他原样放行
// 改法: is_vip 改成 1, vip_expire 改成 2030-01-01 的时间戳(和 regist_time 同格式)
// 只改本地收到的一份数据, 不发任何东西出去, 不含任何账号信息
try {
  var obj = JSON.parse($response.body);
  if (obj && obj.member_info && typeof obj.member_info.is_vip !== 'undefined') {
    obj.member_info.is_vip = 1;
    obj.member_info.vip_expire = '1893456000';
    console.log('[doc88] is_vip -> 1');
    $notify('道客重写已触发', 'is_vip 已改成 1', '脚本跑起来了, 去看 App 里会员状态变没变');
    $done({ body: JSON.stringify(obj) });
  } else {
    $done({});
  }
} catch (e) {
  $done({});
}
