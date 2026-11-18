"""Fake Firebase (Auth + Firestore REST), Brevo and GitHub for offline testing of cloud mode. python cloud_fake.py PORT"""
import http.server,socketserver,json,sys,threading,urllib.parse as U
S={'docs':{},'writes':0,'brevo':[],'github':{},'fail':0,'logins':0}
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s,*a):pass
    def out(s,o,code=200):
        b=json.dumps(o).encode();s.send_response(code);s.send_header('Content-Type','application/json');s.send_header('Content-Length',str(len(b)));s.end_headers();s.wfile.write(b)
    def body(s):
        n=int(s.headers.get('Content-Length',0));return s.rfile.read(n) if n else b''
    def do_GET(s):
        u=U.urlparse(s.path);q=U.parse_qs(u.query)
        if u.path=='/_state':return s.out({'writes':S['writes'],'docs':sorted(S['docs']),'brevo':S['brevo'],'github':{k:len(v) for k,v in S['github'].items()},'logins':S['logins']})
        if u.path=='/_ctl':
            S['fail']=int(q.get('fail',['0'])[0])
            if 'reset' in q:S['docs'].clear();S['writes']=0;S['brevo'].clear();S['github'].clear()
            return s.out({'ok':1})
        if '/documents/skyline_backup/' in u.path:
            if S['fail']:return s.out({'error':{'code':500,'status':'INTERNAL'}},500)
            if s.headers.get('Authorization')!='Bearer tok123':return s.out({'error':{'code':403,'status':'PERMISSION_DENIED'}},403)
            n=u.path.rsplit('/',1)[1];d=S['docs'].get(n)
            if d is None:return s.out({'error':{'code':404,'message':'Document "projects/p/databases/(default)/documents/skyline_backup/%s" not found.'%n,'status':'NOT_FOUND'}},404)
            return s.out({'name':n,'fields':d})
        s.out({'e':'nf'},404)
    def do_PATCH(s):
        u=U.urlparse(s.path);b=json.loads(s.body() or b'{}')
        if S['fail']:return s.out({'error':{'code':500}},500)
        if s.headers.get('Authorization')!='Bearer tok123':return s.out({'error':{'code':403}},403)
        n=u.path.rsplit('/',1)[1];S['docs'][n]=b['fields'];S['writes']+=1;s.out({'name':n,'fields':b['fields']})
    def do_POST(s):
        u=U.urlparse(s.path);b=json.loads(s.body() or b'{}')
        if 'signInWithPassword' in u.path:
            if S['fail']:return s.out({'error':{'code':500}},500)
            S['logins']+=1
            if b.get('email')=='sync@test.dev' and b.get('password')=='pw-sync':return s.out({'idToken':'tok123'})
            return s.out({'error':{'message':'INVALID_PASSWORD'}},400)
        if u.path=='/brevo':
            if s.headers.get('api-key')!='key-ok':return s.out({'message':'Key not found'},401)
            S['brevo'].append(b);return s.out({'messageId':'x'},201)
        s.out({'e':'nf'},404)
    def do_PUT(s):
        u=U.urlparse(s.path);b=json.loads(s.body() or b'{}')
        if u.path.startswith('/repos/'):
            if s.headers.get('Authorization')!='Bearer ghp_test':return s.out({'message':'Bad credentials'},401)
            if u.path in S['github']:return s.out({'message':'sha wasn\'t supplied'},422)
            S['github'][u.path]=b['content'];return s.out({'content':{}},201)
        s.out({'e':'nf'},404)
class T(socketserver.ThreadingMixIn,http.server.HTTPServer):daemon_threads=True
if __name__=='__main__':T(('127.0.0.1',int(sys.argv[1])),H).serve_forever()
