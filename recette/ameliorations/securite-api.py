import json, urllib.request as U, hmac, hashlib, struct, time, base64, gzip
B='http://127.0.0.1:3311/fabio/api/'
def call(p, body=None, tok=None, method=None):
    r=U.Request(B+p, data=json.dumps(body).encode() if body is not None else None, method=method or ('POST' if body is not None else 'GET'), headers={'Content-Type':'application/json', **({'Authorization':'Bearer '+tok} if tok else {})})
    try:
        with U.urlopen(r) as x: return x.status, x.read(), dict(x.headers)
    except U.HTTPError as e: return e.code, e.read(), {}
def totp(sec, d=0):
    k=base64.b32decode(sec+'='*(-len(sec)%8)); t=int(time.time()//30)+d
    h=hmac.new(k, struct.pack('>Q',t), hashlib.sha1).digest(); o=h[-1]&15
    return '%06d'%((struct.unpack('>I',h[o:o+4])[0]&0x7fffffff)%1000000)
st,b,_=call('login',{'login':'admin','password':'TestAdmin12345'}); tok=json.loads(b)['token']; print('login',st)
st,b,_=call('security',tok=tok); print('security',json.loads(b))
st,b,_=call('2fa/setup',{},tok); sec=json.loads(b)['secret']; print('setup', json.loads(b)['uri'][:50])
print('enable bad', call('2fa/enable',{'otp':'000000'},tok)[0])
print('enable ok', call('2fa/enable',{'otp':totp(sec)},tok)[:2])
st,b,_=call('login',{'login':'admin','password':'TestAdmin12345'}); print('login no otp',st,json.loads(b))
st,b,_=call('login',{'login':'admin','password':'TestAdmin12345','otp':'123456'}); print('login bad otp',st)
st,b,_=call('login',{'login':'admin','password':'TestAdmin12345','otp':totp(sec,1)}); print('login otp',st)
print('replay', call('login',{'login':'admin','password':'TestAdmin12345','otp':totp(sec,1)})[0])
st,b,h=call('backup',{},tok); print('backup', st, h.get('Content-Disposition'), len(b)); d=json.loads(gzip.decompress(b)); print('files', len(d['files']), sorted(d['files'])[:6])
open('/tmp/bk.json.gz','wb').write(b)
st,b,_=call('security',tok=tok); j=json.loads(b); print('list', j['backups'], j['on'])
name=j['backups'][0]['name']; st,b,_=call('backup?name='+name, tok=tok); print('get by name', st, len(b))
print('traversal', call('backup?name=../_2fa.json', tok=tok)[0])
print('disable', call('2fa/disable',{'otp':totp(sec,-1)},tok)[:2])
