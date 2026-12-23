var body = '';
try { body = $request.body || ''; } catch (e) {}
var safe = body.replace(/tubetoken[^,&"]*[:=][^,&"]+/gi, 'tubetoken=***').replace(/PDDAccessToken[^,&"]*[:=][^,&"]+/gi, 'PDDAccessToken=***');
$notify('果园任务请求体', $request.url.split('?')[0], safe.slice(0, 900));
$done({});
