import http.client as h, xml.etree.ElementTree as E,datetime,os,base64,hashlib
import getpass,subprocess,threading,json,webbrowser,sys
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote
from ipaddress import IPv4Address
from xml.sax.saxutils import escape

if __name__ == '__main__' and sys.argv[1:] == ['--check']:
 import runpy
 runpy.run_module('smoke', run_name='__main__')
 raise SystemExit(0)

ip=str(IPv4Address(os.environ.get('TAPO_IP') or input('Camera IPv4 address: ').strip()))
username=os.environ.get('TAPO_USER') or input('Camera username: ').strip()
password=os.environ.pop('TAPO_PASSWORD','') or getpass.getpass('Camera password: ')
if not username or not password:
 raise SystemExit('Camera username and password are required.')
def b(x):return base64.b64encode(x).decode()
def call(s,m,a='',path=None):
 n=os.urandom(20);t=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
 d=b(hashlib.sha1(n+t.encode()+password.encode()).digest())
 ns='http://www.onvif.org/'+('ver20' if s in ['ptz','imaging','analytics'] else 'ver10')+'/'+s+'/wsdl'
 w='http://docs.oasis-open.org/wss/2004/01/oasis-200401-wss-'
 x=f"""<s:Envelope xmlns:s="http://www.w3.org/2003/05/soap-envelope" xmlns:u="{w}wssecurity-utility-1.0.xsd" xmlns:w="{w}wssecurity-secext-1.0.xsd" xmlns:p="{ns}" xmlns:tt="http://www.onvif.org/ver10/schema"><s:Header><w:Security s:mustUnderstand="1"><w:UsernameToken><w:Username>{escape(username)}</w:Username><w:Password Type="{w}username-token-profile-1.0#PasswordDigest">{d}</w:Password><w:Nonce EncodingType="{w}soap-message-security-1.0#Base64Binary">{b(n)}</w:Nonce><u:Created>{t}</u:Created></w:UsernameToken></w:Security></s:Header><s:Body><p:{m}>{a}</p:{m}></s:Body></s:Envelope>"""
 c=h.HTTPConnection(ip,2020,timeout=4);c.request('POST','/onvif/service',x.encode('utf-8'),{'Content-Type':f'application/soap+xml; charset=utf-8; action="{ns}/{m}"'})
 r=c.getresponse();z=E.fromstring(r.read())
 for e in z.iter():e.tag=e.tag.split('}')[-1]
 result=z.find('Body')[0]
 if result.tag!=m+'Response':raise ValueError(result.findtext('.//Text') or 'Camera rejected '+m)
 return result
def show(z):print(E.tostring(z,encoding='unicode'))
def arg(k,v):return f'<p:{k}>{v}</p:{k}>'
P=arg('ProfileToken','profile_1')
V=arg('VideoSourceToken','raw_vs1')
fields=['Brightness','ColorSaturation','Contrast','Sharpness']
def number(v,lo=-1,hi=1):
 v=float(v)
 if not lo<=v<=hi:raise ValueError('Outside camera range')
 return v

def control(d):
 op=d['op']
 if op=='status':
  pos=call('ptz','GetStatus',P).find('.//Position/PanTilt')
  return {k:float(pos.get(k)) for k in 'xy'}
 if op in ('relative','absolute'):
  tag='Translation' if op=='relative' else 'Position'
  xy=f'x="{number(d["x"])}" y="{number(d["y"])}"'
  speed=number(d['speed'],.05,1)
  call('ptz',op.title()+'Move',P+arg(tag,f'<tt:PanTilt {xy}/>')+arg('Speed',f'<tt:PanTilt x="{speed}" y="{speed}"/>'))
 elif op=='stop':call('ptz','Stop',P+arg('PanTilt','true'))
 elif op in ('image','set'):
  if op=='set':
   settings=''.join(f'<tt:{k}>{int(number(d[k],0,100))}</tt:{k}>' for k in fields)
   call('imaging','SetImagingSettings',V+arg('ImagingSettings',settings)+arg('ForcePersistence','false'))
  z=call('imaging','GetImagingSettings',V)
  return {k:float(z.findtext('.//'+k)) for k in fields}
 else:raise ValueError('Unknown operation')
 return {}

def video(n):
 stream='8' if n=='vpn' else n
 url=f'rtsp://{quote(username,safe="")}:{quote(password,safe="")}@{ip}:554/stream{stream}'
 proc=subprocess.Popen([sys.executable,str(Path(__file__).resolve().with_name('reader.py')),n],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
 proc.stdin.write((url+'\n').encode())
 proc.stdin.close()
 return proc

def unwrap_still(frame):
 # Tapo sometimes sends a complete JFIF at the start of RFC 2435 scan data.
 # Only strip a wrapper if a second SOI immediately follows the SOS header.
 pos=2
 while pos+4<=len(frame) and frame[pos]==255:
  marker=frame[pos+1]
  size=int.from_bytes(frame[pos+2:pos+4],'big')
  if size<2:break
  pos+=2+size
  if marker==0xda:
   if frame.startswith(b'\xff\xd8',pos) and frame.endswith(b'\xff\xd9\xff\xd9'):
    return frame[pos:-2]
   break
 return frame

def frames(proc):
 while line:=proc.stdout.readline():
  size,stamp=map(int,line.split())
  if not 0<size<=16000000:return
  frame=proc.stdout.read(size)
  if len(frame)!=size or not frame.startswith(b'\xff\xd8'):return
  yield frame,stamp

def latest(proc,connection):
 # Drain the reader independently. One waiting frame bounds local latency.
 import queue,select
 pending=queue.Queue(maxsize=1)
 done=threading.Event()
 def pump():
  try:
   for item in frames(proc):
    try:pending.get_nowait()
    except queue.Empty:pass
    pending.put_nowait(item)
  finally:done.set()
 threading.Thread(target=pump,daemon=True).start()
 while not done.is_set() or not pending.empty():
  # Aborting a stalled stream should also release its camera connection.
  if select.select([connection],[],[],0)[0]:return
  try:item=pending.get(timeout=.4)
  except queue.Empty:continue
  yield item

host='127.0.0.1:8260'
lock=threading.Lock()
class App(BaseHTTPRequestHandler):
 def reply(self,data,mime='application/json',status=200):
  self.send_response(status)
  self.send_header('Content-Type',mime)
  self.send_header('Cache-Control','no-store')
  self.send_header('Cross-Origin-Resource-Policy','same-origin')
  self.send_header('X-Frame-Options','DENY')
  self.end_headers()
  self.wfile.write(data)
 def do_POST(self):
  if self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or self.path!='/api' or self.headers.get('Content-Type')!='application/json':return self.send_error(403)
  try:
   data=json.loads(self.rfile.read(min(4096,max(0,int(self.headers['Content-Length'])))))
   with lock:result=control(data)
   self.reply(json.dumps(result).encode())
  except Exception as e:self.reply(json.dumps({'error':str(e)}).encode(),status=400)
 def do_GET(self):
  if self.headers.get('Host')!=host or self.headers.get('Sec-Fetch-Site')=='cross-site':return self.send_error(403)
  if self.path=='/':return self.reply(Path(__file__).with_name('index.html').read_bytes().replace(b'{{CAMERA_IP}}',ip.encode()),'text/html; charset=utf-8')
  if self.path=='/still':
   proc=video('8')
   timer=threading.Timer(35,proc.kill)
   timer.start()
   try:
    result=next(frames(proc),None)
    if not result:return self.send_error(502)
    frame,stamp=result
    self.reply(json.dumps({'jpeg':b(unwrap_still(frame)),'ms':stamp/1000}).encode())
   finally:
    timer.cancel()
    proc.kill()
    proc.wait()
   return
  if self.path not in ['/live/1','/live/2','/live/vpn']:return self.send_error(404)
  self.connection.settimeout(6)
  mode=self.path.split('/')[-1]
  proc=video(mode)
  try:
   import struct
   self.reply(b'','application/octet-stream')
   for frame,stamp in latest(proc,self.connection):
    if mode=='vpn':frame=unwrap_still(frame)
    self.wfile.write(struct.pack('!Id',len(frame),stamp/1000)+frame)
  except OSError:pass
  finally:
   proc.kill()
   proc.wait()
 def log_message(self,*args):pass

if __name__=='__main__':
 server=ThreadingHTTPServer(('127.0.0.1',8260),App)
 print('Open http://'+host+'  -  Ctrl+C to stop')
 webbrowser.open('http://'+host)
 try:server.serve_forever()
 except KeyboardInterrupt:pass
