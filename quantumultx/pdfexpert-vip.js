/******************************
PDF Expert (PDF 点睛) 订阅状态重写 — 练手
目标接口: POST https://license.pdfexpert.com/api/2.0/pdfexpert6/account/attach_receipt
抓包结论 (2026-12-08, v7.26.4, iPhone 13 Pro Max):
  App 启动时把苹果收据 POST 到这个接口,服务端验过收据后
  在响应 linkedProducts[].inAppStates 里返回订阅状态,App 据此判断 Premium 是否生效。
  免费账号实测: com.readdle.PDFExpert5 的 inAppStates 为 [],startDate/endDate 为 null;
  同一响应里 Mac 产品带一条 active 的免费 AI 权益 (productId pdfexpert-free-ai),
  说明 start/end 为 null + 一条 active 的 inAppState 是 App 认的形状。
做法: 改响应,给 PDFExpert5 补一条 active 的订阅状态,不动请求(2023 年那套
  换请求体塞假收据的做法已失效:接口换了,服务端还会拿收据去苹果验)。
注意: Premium 的 entitlement 与 productId 是按命名规律推测的,未经核实。
  若实测不生效,先开 7 天免费试用再抓一次包,把响应里真实的 entitlement 换进来,
  试用记得 7 天内取消。
作者: MUSE
更新时间: 2026-12-08
使用声明: 仅供学习与交流
*******************************/

var ENTITLEMENTS = ["ios.pe.premium"]; // 待核实:按 ios.pe.ai-features / ios.pe.free-ai-features 的命名规律推测
var PRODUCT_ID = "pdfexpert-premium"; // 待核实

try {
  var body = JSON.parse($response.body);
  var products = body.linkedProducts || [];
  var hit = false;
  for (var i = 0; i < products.length; i++) {
    if (products[i].bundleId === "com.readdle.PDFExpert5") {
      products[i].inAppStates = products[i].inAppStates || [];
      products[i].inAppStates.push({
        "entitlements": ENTITLEMENTS,
        "type": "subscription",
        "productId": PRODUCT_ID,
        "state": "active"
      });
      hit = true;
    }
  }
  $notification.post("PDF Expert 重写已触发", hit ? "已补 active 订阅状态" : "未找到 PDFExpert5 产品", "重启 App 后看 Premium 是否亮起");
  $done({ body: JSON.stringify(body) });
} catch (e) {
  $notification.post("PDF Expert 重写异常", "", String(e));
  $done({});
}
