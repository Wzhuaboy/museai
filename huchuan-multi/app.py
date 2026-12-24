import os,json,hashlib,secrets,time,re
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlparse,parse_qs
PORT=int(os.environ.get("PORT","8898")); DATA=os.environ.get("DATA","./data"); ADMIN=os.environ.get("ADMIN_PASS","");ADMIN_FILE=os.path.join(DATA,'admin.txt')
if os.path.exists(ADMIN_FILE):ADMIN=open(ADMIN_FILE).read().strip()
os.makedirs(DATA,exist_ok=True); DB=os.path.join(DATA,"db.json")
def load():
 try:return json.load(open(DB))
 except:return {"rooms":{}}
def save(d):json.dump(d,open(DB,"w"))
def clean(d):
 now=time.time()
 for rn,r in d.get('rooms',{}).items():
  r['msgs']=[m for m in r.get('msgs',[]) if isinstance(m,list) and now-m[0]<172800]
  fd=os.path.join(DATA,'files',rn)
  if os.path.isdir(fd):
   for fn in os.listdir(fd):
    fp=os.path.join(fd,fn)
    if now-os.path.getmtime(fp)>172800:os.remove(fp)
def hp(pw,salt=None):
 salt=salt or secrets.token_hex(16);h=hashlib.pbkdf2_hmac("sha256",pw.encode(),bytes.fromhex(salt),200000).hex();return salt,h
PAGE="""<!doctype html><meta name=viewport content='width=device-width,initial-scale=1'><title>互传</title><style>body{background:#f6f7f9;color:#111}@media(prefers-color-scheme:dark){body{background:#111;color:#eee}input{background:#222;color:#eee;border-color:#444}#msgs{border-color:#444}}input,button{font-size:16px;padding:12px;border-radius:10px;border:1px solid #ddd;width:100%;box-sizing:border-box;margin:6px 0}button{background:#2563eb;color:#fff;border:0;width:auto;padding:10px 18px}pre button{padding:6px 12px;font-size:14px}h2{text-align:center}</style>
<body style='font-family:system-ui;max-width:700px;margin:auto;padding:16px'><h2 id=t></h2>
<div id=login><input id=p type=password placeholder=密码 style='width:70%;padding:10px'><button onclick=login()>进入</button></div>
<div id=app style=display:none><div id=msgs style='height:60vh;overflow:auto;border:1px solid #ddd;padding:8px'></div>
<input id=m style='width:75%;padding:10px' placeholder=输入文字><button onclick=send()>发送</button>
<input type=file id=f onchange=up()></div>
<script>const room=location.pathname.split('/')[1];t.textContent=room;let tok='';document.addEventListener('visibilitychange',()=>{if(document.hidden)location.reload()});
async function login(){let r=await fetch('/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({room,p:p.value})});let d=await r.json();if(d.ok){tok=d.tok;show()}else alert('密码错误')}
function show(){loginEl=document.getElementById('login');loginEl.style.display='none';app.style.display='block';poll();setInterval(poll,2000)}
async function poll(){let r=await fetch('/api/msgs?room='+room,{headers:{Authorization:tok}});let d=await r.json();msgs.innerHTML=d.map(x=>'<p>'+x+'</p>').join('')}
async function send(){await fetch('/api/send',{method:'POST',headers:{'Content-Type':'application/json',Authorization:tok},body:JSON.stringify({room,text:m.value})});m.value='';poll()}
async function up(){if(f.files[0].size>104857600){alert('文件超过100MB');return}let fd=new FormData();fd.append('room',room);fd.append('file',f.files[0]);await fetch('/api/upload',{method:'POST',headers:{Authorization:tok},body:fd});poll()}
</script>"""
ADMIN_PAGE="""<!doctype html><meta name=viewport content='width=device-width,initial-scale=1'><title>管理</title><style>body{background:#f6f7f9;color:#111}@media(prefers-color-scheme:dark){body{background:#111;color:#eee}input{background:#222;color:#eee;border-color:#444}#msgs{border-color:#444}}input,button{font-size:16px;padding:12px;border-radius:10px;border:1px solid #ddd;width:100%;box-sizing:border-box;margin:6px 0}button{background:#2563eb;color:#fff;border:0;width:auto;padding:10px 18px}pre button{padding:6px 12px;font-size:14px}h2{text-align:center}</style>
<body style='font-family:system-ui;max-width:700px;margin:auto;padding:16px'><h2>客户管理</h2>
<input id=ap type=password placeholder=管理员密码><br><br>
<button onclick=invite()>生成客户链接</button><button onclick=list()>查看客户</button><br><br><input id=room placeholder=客户名称>
<input id=npw type=password placeholder=新管理员密码><button onclick=chpw()>改管理员密码</button><br><br><button onclick=act('create')>创建</button><button onclick=act('reset')>重置密码</button><pre id=out></pre>
<script>function cp(t){let a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();document.execCommand('copy');a.remove()}async function invite(){let r=await fetch('/api/invite',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({ap:ap.value})});let u=location.origin+'/join/'+await r.text();out.innerHTML=u+'<button id=cp2>复制</button>';cp2.onclick=()=>{cp(u);cp2.textContent='已复制'}}
async function list(){let r=await fetch('/api/list',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({ap:ap.value})});let t=await r.text();out.innerHTML=t.split(String.fromCharCode(10)).map(x=>x+' <button data-u="'+location.origin+'/'+x+'">复制聊天地址</button>').join('<br>');out.querySelectorAll('button').forEach(b=>b.onclick=()=>{cp(b.dataset.u);b.textContent='已复制'})}
async function chpw(){let r=await fetch('/api/chpw',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({ap:ap.value,npw:npw.value})});out.textContent=await r.text()}
async function act(a){let r=await fetch('/api/admin',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({ap:ap.value,act:a,room:room.value,pw:''})});out.textContent=await r.text()}</script>"""
JOIN="""<!doctype html><meta name=viewport content='width=device-width,initial-scale=1'><body style='font-family:system-ui;max-width:420px;margin:40px auto;padding:20px;background:#fff;border-radius:16px'><h2>创建账户<style>body{background:#f6f7f9;color:#111}@media(prefers-color-scheme:dark){body{background:#111;color:#eee}input{background:#222;color:#eee;border-color:#444}#msgs{border-color:#444}}input,button{font-size:16px;padding:12px;border-radius:10px;border:1px solid #ddd;width:100%;box-sizing:border-box;margin:6px 0}button{background:#2563eb;color:#fff;border:0;width:auto;padding:10px 18px}pre button{padding:6px 12px;font-size:14px}h2{text-align:center}</style></h2><input id=n placeholder=名称(英文数字)><br><br><input id=p type=password placeholder=设置密码><br><br><button onclick=go()>创建</button><pre id=o></pre><script>function cp(t){let a=document.createElement('textarea');a.value=t;document.body.appendChild(a);a.select();document.execCommand('copy');a.remove()}async function go(){let r=await fetch('/api/join',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({code:location.pathname.split('/')[2],name:n.value,p:p.value})});let t=await r.text();o.innerHTML=t+'<br>'+location.origin+'/'+n.value+'<br><button id=cpb>一键复制网址</button>';cpb.onclick=()=>{cp(location.origin+'/'+n.value);cpb.textContent='已复制'}} </script>"""
class H(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def body(self):return json.loads(self.rfile.read(int(self.headers.get('Content-Length',0))) or b'{}')
 def sendb(self,b,ct='text/html; charset=utf-8',code=200):
  if isinstance(b,str):b=b.encode()
  self.send_response(code);self.send_header('Content-Type',ct);self.send_header('Content-Length',len(b));self.end_headers();self.wfile.write(b)
 def do_GET(self):
  u=urlparse(self.path)
  if u.path=='/admin':return self.sendb(ADMIN_PAGE)
  if u.path=='/api/msgs':
   room=parse_qs(u.query).get('room',[''])[0];d=load();clean(d);save(d);r=d['rooms'].get(room)
   if not r or self.headers.get('Authorization') not in r.get('tokens',[]):return self.sendb('[]','application/json',401)
   return self.sendb(json.dumps([m[1] for m in r['msgs']],ensure_ascii=False),'application/json')
  if u.path.startswith('/file/'):
   parts=u.path.split('/');room,fn=parts[2],parts[3];d=load();r=d['rooms'].get(room);q=parse_qs(u.query)
   if not r or q.get('tok',[''])[0] not in r.get('tokens',[]):return self.sendb('unauth',code=401)
   fp=os.path.join(DATA,'files',room,fn)
   if not os.path.exists(fp):return self.sendb('not found',code=404)
   return self.sendb(open(fp,'rb').read(),'application/octet-stream')
  if u.path.startswith('/join/'):return self.sendb(JOIN)
  if re.fullmatch(r'/[A-Za-z0-9_-]+',u.path):return self.sendb(PAGE)
  self.sendb('not found',code=404)
 def do_POST(self):
  d=load()
  if self.path=='/api/admin':
   b=self.body()
   if not ADMIN or b.get('ap')!=ADMIN:return self.sendb('管理员密码错误',code=401)
   room=b['room']
   if not re.fullmatch(r'[A-Za-z0-9_-]+',room):return self.sendb('网址名只能英文数字',code=400)
   old=d['rooms'].get(room,{"msgs":[],"tokens":[]});old.update(salt='',hash='',tokens=[]);d['rooms'][room]=old;save(d)
   return self.sendb('完成: /'+room)
  if self.path=='/api/chpw':
   b=self.body()
   if b.get('ap')!=ADMIN or len(b.get('npw',''))<8:return self.sendb('旧密码错误或新密码少于8位',code=400)
   open(ADMIN_FILE,'w').write(b['npw']);globals()['ADMIN']=b['npw'];return self.sendb('管理员密码已改')
  if self.path=='/api/invite':
   b=self.body()
   if b.get('ap')!=ADMIN:return self.sendb('err',code=401)
   code=secrets.token_hex(8);d.setdefault('invites',[]).append(code);save(d);return self.sendb(code)
  if self.path=='/api/list':
   b=self.body()
   if b.get('ap')!=ADMIN:return self.sendb('err',code=401)
   return self.sendb('\n'.join(d['rooms'].keys()) or '暂无客户')
  if self.path=='/api/join':
   b=self.body()
   if b['code'] not in d.get('invites',[]):return self.sendb('链接无效或已使用',code=400)
   if not re.fullmatch(r'[A-Za-z0-9_-]+',b['name']) or b['name'] in d['rooms']:return self.sendb('名称不可用',code=400)
   salt,h=hp(b['p']);d['rooms'][b['name']]={"msgs":[],"tokens":[],"salt":salt,"hash":h};d['invites'].remove(b['code']);save(d)
   return self.sendb('创建成功，你的网址: /'+b['name'])
  if self.path=='/api/login':
   b=self.body();r=d['rooms'].get(b['room'])
   if r and not r.get('hash'):
    salt,h=hp(b['p']);r.update(salt=salt,hash=h)
   if r and hp(b['p'],r['salt'])[1]==r['hash']:
    tok=secrets.token_hex(24);r.setdefault('tokens',[]).append(tok);save(d);return self.sendb(json.dumps({"ok":1,"tok":tok}),'application/json')
   return self.sendb('{"ok":0}','application/json',401)
  if self.path=='/api/send':
   b=self.body();r=d['rooms'].get(b['room'])
   if not r or self.headers.get('Authorization') not in r.get('tokens',[]):return self.sendb('unauth',code=401)
   clean(d);r['msgs'].append([time.time(),time.strftime('%H:%M ')+b['text']]);save(d);return self.sendb('ok')
  if self.path=='/api/upload':
   ln=int(self.headers.get('Content-Length',0))
   if ln>104857600:return self.sendb('文件超过100MB',code=413)
   raw=self.rfile.read(ln);ct=self.headers.get('Content-Type','');bd=ct.split('boundary=')[-1].encode()
   room=re.search(rb'name="room"\r\n\r\n([^\r]+)',raw).group(1).decode();r=d['rooms'].get(room)
   if not r or self.headers.get('Authorization') not in r.get('tokens',[]):return self.sendb('unauth',code=401)
   m=re.search(rb'filename="([^"]+)"\r\nContent-Type: [^\r]+\r\n\r\n(.*?)\r\n--'+re.escape(bd),raw,re.S)
   fn=os.path.basename(m.group(1).decode());data=m.group(2)
   fd=os.path.join(DATA,'files',room);os.makedirs(fd,exist_ok=True);open(os.path.join(fd,fn),'wb').write(data)
   clean(d);r['msgs'].append([time.time(),time.strftime('%H:%M ')+'<a href="/file/'+room+'/'+fn+'?tok='+self.headers.get('Authorization')+'">文件: '+fn+'</a>']);save(d);return self.sendb('ok')
ThreadingHTTPServer(('0.0.0.0',PORT),H).serve_forever()
