import os,json,hashlib,secrets,time,re
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlparse,parse_qs
PORT=int(os.environ.get("PORT","8898")); DATA=os.environ.get("DATA","./data"); ADMIN=os.environ.get("ADMIN_PASS","")
os.makedirs(DATA,exist_ok=True); DB=os.path.join(DATA,"db.json")
def load():
 try:return json.load(open(DB))
 except:return {"rooms":{}}
def save(d):json.dump(d,open(DB,"w"))
def hp(pw,salt=None):
 salt=salt or secrets.token_hex(16);h=hashlib.pbkdf2_hmac("sha256",pw.encode(),bytes.fromhex(salt),200000).hex();return salt,h
PAGE="""<!doctype html><meta name=viewport content='width=device-width,initial-scale=1'><title>互传</title>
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
async function up(){let fd=new FormData();fd.append('room',room);fd.append('file',f.files[0]);await fetch('/api/upload',{method:'POST',headers:{Authorization:tok},body:fd});poll()}
</script>"""
ADMIN_PAGE="""<!doctype html><meta name=viewport content='width=device-width,initial-scale=1'><title>管理</title>
<body style='font-family:system-ui;max-width:700px;margin:auto;padding:16px'><h2>客户管理</h2>
<input id=ap type=password placeholder=管理员密码><br><br>
<input id=room placeholder=客户网址名(英文数字)>
<button onclick=act('create')>创建</button><button onclick=act('reset')>重置密码</button><pre id=out></pre>
<script>async function act(a){let r=await fetch('/api/admin',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({ap:ap.value,act:a,room:room.value,pw:''})});out.textContent=await r.text()}</script>"""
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
   room=parse_qs(u.query).get('room',[''])[0];d=load();r=d['rooms'].get(room)
   if not r or self.headers.get('Authorization') not in r.get('tokens',[]):return self.sendb('[]','application/json',401)
   return self.sendb(json.dumps(r['msgs'],ensure_ascii=False),'application/json')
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
   r['msgs'].append(time.strftime('%H:%M ')+b['text']);save(d);return self.sendb('ok')
  if self.path=='/api/upload':
   return self.sendb('文件上传演示版暂未接')
ThreadingHTTPServer(('0.0.0.0',PORT),H).serve_forever()
