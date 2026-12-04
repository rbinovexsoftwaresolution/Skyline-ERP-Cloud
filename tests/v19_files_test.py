"""Skyline ERP v1.9 test: department file/photo attach + friendly 404 + portal route aliases.
Usage: run AFTER tests/v16_portal_test.py on the same fresh server (it creates the users used here):
  SKYLINE_SETUP_KEY=TEST-KEY-1234 PORT=8799 python QMS_Project/server_production.py --nobrowser
  python tests/v16_portal_test.py && python tests/v19_files_test.py"""
import json, os, urllib.request, urllib.error

B = os.environ.get('BASE', 'http://127.0.0.1:8799')


def call(path, body=None, tok='', raw=None):
    u = B + path + ('&' if '?' in path else '?') + 'tok=' + tok
    d = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    try:
        with urllib.request.urlopen(urllib.request.Request(u, data=d), timeout=20) as r:
            b = r.read()
            try:
                return r.status, json.loads(b)
            except Exception:
                return r.status, b
    except urllib.error.HTTPError as e:
        b = e.read()
        try:
            return e.code, json.loads(b)
        except Exception:
            return e.code, b


def ul(u, p='secret123'):
    return call('/api/ulogin', {'i': u, 'p': p, 'o': ''})[1].get('t', '')


R = []


def chk(n, c, x=''):
    R.append(bool(c))
    print(('PASS ' if c else 'FAIL ') + n + ('' if c else ' ' + str(x)[:200]))


P, S = ul('prodemp'), ul('salesemp')
OT = call('/api/login', {'p': 'Skyline2026x', 'o': ''})[1].get('t', '')
call('/api/cpa/customer', {'a': 'add', 'uid': 'files.cust', 'password': 'Files2026ok', 'company': 'Files Co'}, OT)
CT = ul('files.cust', 'Files2026ok')
s, j = call('/api/dept/item', {'kind': 'daily_report', 'title': 'File test', 'details': 'x', 'priority': 'Normal'}, P)
chk('item created', s == 200, j)
iid = j.get('id')
s, j = call(f'/api/dept/file?item={iid}&n=report.pdf&t=application/pdf', tok=P, raw=b'%PDF-1.4 test')
chk('upload pdf', s == 200, j)
fid = j.get('id')
chk('exe blocked', call(f'/api/dept/file?item={iid}&n=evil.exe', tok=P, raw=b'MZ')[0] == 400)
chk('html blocked', call(f'/api/dept/file?item={iid}&n=x.html', tok=P, raw=b'<script>')[0] == 400)
chk('empty blocked', call(f'/api/dept/file?item={iid}&n=a.txt', tok=P, raw=b'')[0] in (400, 413))
chk('other dept cannot attach', call(f'/api/dept/file?item={iid}&n=x.txt', tok=S, raw=b'hi')[0] == 404)
s, b = call(f'/api/dept/file?id={fid}', tok=P)
chk('download own', s == 200 and b.startswith(b'%PDF'), b)
chk('other dept cannot download', call(f'/api/dept/file?id={fid}', tok=S)[0] == 403)
s, w = call('/api/dept/workspace', tok=P)
chk('workspace lists file', str(iid) in {str(k) for k in w.get('files', {})}, w.get('files'))
chk('owner can download', call(f'/api/dept/file?id={fid}', tok=OT)[0] == 200)
chk('customer download blocked', call(f'/api/dept/file?id={fid}', tok=CT)[0] == 403)
chk('customer upload blocked', call(f'/api/dept/file?item={iid}&n=x.txt', tok=CT, raw=b'hi')[0] == 403)
chk('other dept cannot delete', call('/api/dept/file/delete', {'id': fid}, S)[0] == 403)
chk('delete own', call('/api/dept/file/delete', {'id': fid}, P)[0] == 200)
chk('deleted file gone', call(f'/api/dept/file?id={fid}', tok=P)[0] == 403)
for pth in ('/customer/', '/Portal', '/customer-login', '/supplier'):
    chk('alias ' + pth, urllib.request.urlopen(B + pth).status == 200)
try:
    urllib.request.urlopen(B + '/nope/xyz')
    chk('unknown path gives 404', False)
except urllib.error.HTTPError as e:
    chk('unknown path gives friendly 404 page', e.code == 404 and b'Page not found' in e.read())
# supplier account type
s, j = call('/api/cpa/customer', {'a': 'add', 'uid': 'sup.one', 'password': 'Supply2026ok', 'company': 'Steel Supplier Co', 'ctype': 'Supplier'}, OT)
chk('supplier created', s == 200, j)
s, j = call('/api/cpa/list', tok=OT)
rows = [c for c in (j.get('customers') or []) if c['uid'] == 'sup.one']
chk('supplier type stored', rows and rows[0].get('ctype') == 'Supplier', rows)
chk('customer default type', all(c.get('ctype') == 'Customer' for c in j.get('customers', []) if c['uid'] != 'sup.one'))
chk('supplier can log in to portal', bool(ul('sup.one', 'Supply2026ok')))
# supplier <-> customer partner chat
call('/api/cpa/customer', {'a': 'add', 'uid': 'cust.two', 'password': 'Cust2026ok', 'company': 'Second Customer'}, OT)
CU, SU = ul('cust.two', 'Cust2026ok'), ul('sup.one', 'Supply2026ok')
s, j = call('/api/cp/chat/people', tok=SU)
chk('supplier sees only customers', s == 200 and j['people'] and all(x['uid'] != 'sup.one' for x in j['people']), j)
s, j = call('/api/cp/chat/people', tok=CU)
chk('customer sees only suppliers', [x['uid'] for x in j['people']] == ['sup.one'], j)
chk('customer->customer blocked', call('/api/cp/chat', {'to': 'files.cust', 'text': 'hi'}, CU)[0] == 403)
chk('send message', call('/api/cp/chat', {'to': 'sup.one', 'text': 'Need 10 tons steel'}, CU)[0] == 200)
s, j = call('/api/cp/chat/people', tok=SU)
chk('supplier unread=1', j.get('unread') == 1, j)
s, j = call('/api/cp/chat?with=cust.two', tok=SU)
chk('supplier reads message', j['msgs'][-1]['text'] == 'Need 10 tons steel', j)
chk('reply', call('/api/cp/chat', {'to': 'cust.two', 'text': 'Quoted'}, SU)[0] == 200)
chk('unread cleared', call('/api/cp/chat/people', tok=SU)[1]['unread'] == 0)
chk('empty rejected', call('/api/cp/chat', {'to': 'sup.one', 'text': '  '}, CU)[0] == 400)
chk('long rejected', call('/api/cp/chat', {'to': 'sup.one', 'text': 'x' * 1001}, CU)[0] == 400)
s, j = call('/api/cp/chat?with=sup.one', tok=CT)
chk('third party sees only own (empty) thread, not others', s == 200 and j['msgs'] == [], j)
chk('staff blocked from partner chat', call('/api/cp/chat/people', tok=P)[0] == 403)
s, j = call('/api/cpa/chatlog', tok=OT)
chk('owner sees chat log', s == 200 and len(j['msgs']) == 2, j)
chk('staff cannot see chat log', call('/api/cpa/chatlog', tok=P)[0] == 403)
print('TOTAL', sum(R), '/', len(R))
