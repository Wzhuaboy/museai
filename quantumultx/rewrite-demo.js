// rewrite-demo.js - QuantumultX 重写练手脚本
// 作用: 把 https://httpbin.org/json 返回的 slideshow.title 改掉
// 证明重写生效: 改之前标题是 "Sample Slide Show", 开了重写后变成下面这句
// 用法见 QX 规则, 不发任何数据到任何地方, 只改本地收到的一份响应

var body = JSON.parse($response.body);
if (body.slideshow) {
  body.slideshow.title = "重写成功，这是改过的结果";
}
$done({ body: JSON.stringify(body) });
