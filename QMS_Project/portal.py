"""Skyline ERP v1.6 - Customer Portal (server side).

What it adds (nothing existing is changed):
  * role 'customer'  - a login the OWNER creates for a customer company (ID + password)
  * tables cust / cust_orders / cust_updates / cust_docs / cust_invoices / cust_tickets / cust_msgs
  * /api/cp/*   - what the CUSTOMER sees (only their own rows, enforced here, never in the browser)
  * /api/cpa/*  - what Skyline STAFF use to manage it (owner / Sales / Accounts / Production ... by permission)

All data lives in the same SQLite file as the rest of the ERP, so the existing Firebase / Render backup
already protects it.  Uploaded customer documents are stored in data/files and synced like other files.
"""
import json, re, os, time, secrets, sqlite3

G = {}


def attach(g):
    global G
    G = g          # live reference to the server's globals (like setup_live.py)


STAGES = ['Order confirmed', 'Design & drawing approval', 'Material procurement', 'Fabrication',
          'Acoustic lining & painting', 'Quality inspection', 'Dispatch',
          'Installation & commissioning', 'Handover & warranty']
DOC_CATS = ('Drawing / GA', 'Quotation', 'Purchase order', 'Test report', 'Inspection report', 'Invoice',
            'Delivery challan', 'Certificate', 'Manual / O&M', 'Warranty', 'Other')
TICKET_KINDS = ('New enquiry / quotation', 'Service request', 'Complaint', 'Warranty claim', 'General question')
TICKET_STATUS = ('Open', 'In progress', 'Waiting for customer', 'Resolved', 'Closed')
PRIORITIES = ('Low', 'Normal', 'High', 'Urgent')
OPS_DEPTS = ('Sales', 'Production', 'Dispatch', 'Quality', 'Design', 'Projects', 'Service', 'Stores')


def init(c):
    c.executescript("""
    CREATE TABLE IF NOT EXISTS cust(uid TEXT PRIMARY KEY, company TEXT NOT NULL DEFAULT '', contact TEXT NOT NULL DEFAULT '',
        phone TEXT NOT NULL DEFAULT '', email TEXT NOT NULL DEFAULT '', gst TEXT NOT NULL DEFAULT '', address TEXT NOT NULL DEFAULT '',
        city TEXT NOT NULL DEFAULT '', status TEXT NOT NULL DEFAULT 'Active', last_seen TEXT NOT NULL DEFAULT '',
        created_by TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS cust_orders(id INTEGER PRIMARY KEY AUTOINCREMENT, uid TEXT NOT NULL, order_no TEXT NOT NULL DEFAULT '',
        title TEXT NOT NULL, product TEXT NOT NULL DEFAULT '', site TEXT NOT NULL DEFAULT '', spec TEXT NOT NULL DEFAULT '',
        qty TEXT NOT NULL DEFAULT '', po_no TEXT NOT NULL DEFAULT '', po_date TEXT NOT NULL DEFAULT '', due_date TEXT NOT NULL DEFAULT '',
        stage INTEGER NOT NULL DEFAULT 0, hold INTEGER NOT NULL DEFAULT 0, value REAL NOT NULL DEFAULT 0, note TEXT NOT NULL DEFAULT '',
        created_by TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE INDEX IF NOT EXISTS cust_orders_uid ON cust_orders(uid,id DESC);
    CREATE TABLE IF NOT EXISTS cust_updates(id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER NOT NULL, uid TEXT NOT NULL,
        stage INTEGER NOT NULL DEFAULT 0, text TEXT NOT NULL DEFAULT '', by_name TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE INDEX IF NOT EXISTS cust_updates_uid ON cust_updates(uid,id DESC);
    CREATE TABLE IF NOT EXISTS cust_docs(id INTEGER PRIMARY KEY AUTOINCREMENT, uid TEXT NOT NULL, order_id INTEGER NOT NULL DEFAULT 0,
        title TEXT NOT NULL, category TEXT NOT NULL DEFAULT 'Other', file_name TEXT NOT NULL DEFAULT '', file_sn TEXT NOT NULL DEFAULT '',
        needs_approval INTEGER NOT NULL DEFAULT 0, approval TEXT NOT NULL DEFAULT '', approval_note TEXT NOT NULL DEFAULT '', decided_at TEXT NOT NULL DEFAULT '',
        by_name TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE INDEX IF NOT EXISTS cust_docs_uid ON cust_docs(uid,id DESC);
    CREATE TABLE IF NOT EXISTS cust_invoices(id INTEGER PRIMARY KEY AUTOINCREMENT, uid TEXT NOT NULL, order_id INTEGER NOT NULL DEFAULT 0,
        inv_no TEXT NOT NULL DEFAULT '', inv_date TEXT NOT NULL DEFAULT '', due_date TEXT NOT NULL DEFAULT '', amount REAL NOT NULL DEFAULT 0,
        paid REAL NOT NULL DEFAULT 0, note TEXT NOT NULL DEFAULT '', created_by TEXT NOT NULL DEFAULT '', at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE INDEX IF NOT EXISTS cust_invoices_uid ON cust_invoices(uid,id DESC);
    CREATE TABLE IF NOT EXISTS cust_tickets(id INTEGER PRIMARY KEY AUTOINCREMENT, uid TEXT NOT NULL, order_id INTEGER NOT NULL DEFAULT 0,
        kind TEXT NOT NULL DEFAULT 'General question', subject TEXT NOT NULL, details TEXT NOT NULL DEFAULT '', priority TEXT NOT NULL DEFAULT 'Normal',
        status TEXT NOT NULL DEFAULT 'Open', created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE INDEX IF NOT EXISTS cust_tickets_uid ON cust_tickets(uid,id DESC);
    CREATE TABLE IF NOT EXISTS cust_msgs(id INTEGER PRIMARY KEY AUTOINCREMENT, ticket_id INTEGER NOT NULL, uid TEXT NOT NULL,
        by_name TEXT NOT NULL DEFAULT '', side TEXT NOT NULL DEFAULT 'customer', text TEXT NOT NULL, at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
    CREATE INDEX IF NOT EXISTS cust_msgs_ticket ON cust_msgs(ticket_id,id);
    CREATE TABLE IF NOT EXISTS cp_chat(id INTEGER PRIMARY KEY AUTOINCREMENT, a TEXT NOT NULL, b TEXT NOT NULL, sender TEXT NOT NULL, text TEXT NOT NULL, at TEXT NOT NULL DEFAULT '', rd INTEGER NOT NULL DEFAULT 0);
    CREATE INDEX IF NOT EXISTS cp_chat_pair ON cp_chat(a,b,id);
    """)
    try:c.execute("ALTER TABLE cust ADD COLUMN ctype TEXT NOT NULL DEFAULT 'Customer'")
    except Exception:pass
    c.commit()


# ------------------------------------------------------------------ helpers
def _now():
    return time.strftime('%Y-%m-%d %H:%M:%S')


def _txt(x, n):
    return re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f<>]', '', str(x or '')).strip()[:n]


def _num(x):
    try:
        v = float(str(x if x not in (None, '') else 0).replace(',', ''))
        return v if v == v and abs(v) < 1e12 else 0.0
    except Exception:
        return 0.0


def _date(x):
    x = str(x or '')[:10]
    if not x:
        return ''
    time.strptime(x, '%Y-%m-%d')
    return x


def _int(x, d=0):
    try:
        return int(x)
    except Exception:
        return d


def _bad(s, m, code=400):
    return s.out({'e': m}, code=code)


def _order_view(r):
    d = dict(r)
    st = max(0, min(len(STAGES), d['stage']))
    d['stage'] = st
    d['percent'] = round(st * 100 / len(STAGES))
    today = time.strftime('%Y-%m-%d')
    if st >= len(STAGES):
        d['status'] = 'Completed'
    elif d['hold']:
        d['status'] = 'On hold'
    elif d['due_date'] and d['due_date'] < today:
        d['status'] = 'Delayed'
    else:
        d['status'] = 'In progress' if st else 'Confirmed'
    d['current'] = STAGES[st] if st < len(STAGES) else 'Handed over'
    return d


def perms(w):
    """What this staff login may do in the customer portal admin."""
    role, dept = w['role'], w.get('dept', '')
    own = role == 'owner'
    return {
        'account': own,
        'order': own or dept == 'Sales',
        'stage': own or dept in ('Sales', 'Production', 'Dispatch', 'Quality', 'Design', 'Projects'),
        'doc': own or dept in ('Sales', 'Design', 'Quality', 'Projects', 'Accounts'),
        'invoice': own or dept in ('Accounts', 'Sales'),
        'ticket': own or dept in ('Sales', 'Service', 'Quality', 'Projects'),
        'view': own or dept in OPS_DEPTS or dept == 'Accounts',
    }


def _notify_staff(c, title, body, kind, ref, depts=('Sales', 'Service')):
    ids = ['owner']
    for dp in depts:
        ids += [r['uid'] for r in c.execute("select uid from u where role='dept_owner' and dept=?", (dp,))]
    G['notify_users'](c, ids, title, body, kind, ref)


def _notify_customer(c, uid, title, body, kind='portal', ref=0):
    G['notify_users'](c, [uid], title, body, kind, ref)


def _contact(c):
    g = lambda k: (c.execute('select v from s where k=?', (k,)).fetchone() or {'v': ''})['v'] if True else ''
    try:
        return {'owner': g('owner_name'), 'title': g('owner_title'), 'email': g('owner_contact'), 'phone': g('owner_phone')}
    except Exception:
        return {}


def _cust_row(c, uid):
    return c.execute('select * from cust where uid=?', (uid,)).fetchone()


# ------------------------------------------------------------------ customer side
def cp_get(s, p, q, w):
    c = G['db']()
    try:
        uid = w['uid']
        cu = _cust_row(c, uid)
        if not cu or cu['status'] != 'Active':
            return _bad(s, 'This customer account is not active. Please contact Skyline.', 403)
        if p == '/api/cp/chat/people':
            mine = cu['ctype'] if 'ctype' in cu.keys() else 'Customer'
            want = 'Supplier' if mine != 'Supplier' else 'Customer'
            L = []
            for r in c.execute("select uid,company,ctype from cust where status='Active' and uid!=? and coalesce(ctype,'Customer')=? order by company collate nocase", (uid, want)):
                a, b2 = sorted([uid, r['uid']])
                m = c.execute('select text,at from cp_chat where a=? and b=? order by id desc limit 1', (a, b2)).fetchone()
                un = c.execute('select count(*) from cp_chat where a=? and b=? and sender!=? and rd=0', (a, b2, uid)).fetchone()[0]
                L.append({'uid': r['uid'], 'company': r['company'], 'last': (m['text'][:60] if m else ''), 'at': (m['at'] if m else ''), 'unread': un})
            return s.out({'people': L, 'mine': mine, 'unread': sum(x['unread'] for x in L)})
        if p == '/api/cp/chat':
            other = _txt(q.get('with', [''])[0], 30).lower()
            orow = _cust_row(c, other)
            mine = cu['ctype'] if 'ctype' in cu.keys() else 'Customer'
            if not orow or orow['status'] != 'Active' or (orow['ctype'] if 'ctype' in orow.keys() else 'Customer') == mine:
                return _bad(s, 'You can only chat with ' + ('customers' if mine == 'Supplier' else 'suppliers') + '.', 403)
            a, b2 = sorted([uid, other])
            c.execute('update cp_chat set rd=1 where a=? and b=? and sender!=?', (a, b2, uid));c.commit()
            msgs = [dict(r) for r in c.execute('select id,sender,text,at from cp_chat where a=? and b=? order by id desc limit 100', (a, b2))][::-1]
            return s.out({'with': other, 'company': orow['company'], 'msgs': msgs, 'me': uid})
        if p == '/api/cp/all':
            orders = [_order_view(r) for r in c.execute('select * from cust_orders where uid=? order by id desc', (uid,))]
            for o in orders:
                o.pop('created_by', None)
            ups = [dict(r) for r in c.execute('select * from cust_updates where uid=? order by id desc limit 60', (uid,))]
            docs = [dict(r) for r in c.execute('select * from cust_docs where uid=? order by id desc', (uid,))]
            for d in docs:
                d.pop('file_sn', None)
            inv = [dict(r) for r in c.execute('select * from cust_invoices where uid=? order by id desc', (uid,))]
            for i in inv:
                i.pop('created_by', None)
                i['balance'] = round(i['amount'] - i['paid'], 2)
            tks = [dict(r) for r in c.execute('select * from cust_tickets where uid=? order by id desc', (uid,))]
            for t in tks:
                t['replies'] = c.execute('select count(*) from cust_msgs where ticket_id=?', (t['id'],)).fetchone()[0]
                t['last_side'] = (c.execute('select side from cust_msgs where ticket_id=? order by id desc limit 1', (t['id'],)).fetchone() or {'side': ''})['side']
            prof = dict(cu)
            out = {'profile': prof, 'orders': orders, 'updates': ups, 'docs': docs, 'invoices': inv, 'tickets': tks,
                   'stages': STAGES, 'doc_cats': DOC_CATS, 'ticket_kinds': TICKET_KINDS, 'priorities': PRIORITIES,
                   'company': G['company'](), 'now': _now()}
            seen = cu['last_seen']
            c.execute('update cust set last_seen=? where uid=?', (_now(), uid))
            c.commit()
            out['last_seen'] = seen
            out['contact'] = _contact(c)
            return s.out(out)
        if p == '/api/cp/ticket':
            tid = _int((q.get('id') or ['0'])[0])
            t = c.execute('select * from cust_tickets where id=? and uid=?', (tid, uid)).fetchone()
            if not t:
                return _bad(s, 'Request not found', 404)
            m = [dict(r) for r in c.execute('select id,by_name,side,text,at from cust_msgs where ticket_id=? order by id', (tid,))]
            return s.out({'ticket': dict(t), 'msgs': m})
        if p == '/api/cp/doc':
            did = _int((q.get('id') or ['0'])[0])
            d = c.execute('select * from cust_docs where id=? and uid=?', (did, uid)).fetchone()
            if not d or not d['file_sn']:
                return _bad(s, 'File not found', 404)
            fp = os.path.join(G['F'], os.path.basename(d['file_sn']))
            if not os.path.isfile(fp):
                return _bad(s, 'File not found', 404)
            from urllib.parse import quote
            return s.out(open(fp, 'rb').read(), 'application/octet-stream', x={
                'Content-Disposition': "attachment; filename*=UTF-8''" + quote(d['file_name'] or 'document')})
        return _bad(s, 'Not found', 404)
    finally:
        c.close()


def cp_post(s, p, q, b, w):
    try:
        j = json.loads(b or b'{}')
        assert isinstance(j, dict)
    except Exception:
        return _bad(s, 'Invalid request')
    c = G['db']()
    try:
        uid = w['uid']
        cu = _cust_row(c, uid)
        if not cu or cu['status'] != 'Active':
            return _bad(s, 'This customer account is not active. Please contact Skyline.', 403)
        who = cu['company'] or cu['contact'] or uid
        if p == '/api/cp/chat':
            other = _txt(j.get('to'), 30).lower()
            text = str(j.get('text') or '').strip()
            orow = _cust_row(c, other)
            mine = cu['ctype'] if 'ctype' in cu.keys() else 'Customer'
            if not text or len(text) > 1000:
                return _bad(s, 'Message must be 1 to 1000 characters.')
            if not orow or orow['status'] != 'Active' or (orow['ctype'] if 'ctype' in orow.keys() else 'Customer') == mine:
                return _bad(s, 'You can only chat with ' + ('customers' if mine == 'Supplier' else 'suppliers') + '.', 403)
            if c.execute("select count(*) from cp_chat where sender=? and at>=?", (uid, time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(time.time() - 60)))).fetchone()[0] >= 20:
                return _bad(s, 'Too many messages. Please wait a minute.', 429)
            a, b2 = sorted([uid, other])
            c.execute('insert into cp_chat(a,b,sender,text,at) values(?,?,?,?,?)', (a, b2, uid, text, _now()))
            _notify_customer(c, other, 'New message from ' + who, text[:80], 'portal_chat', 0)
            c.commit()
            return s.out({'ok': 1})
        if p == '/api/cp/ticket':
            subj = _txt(j.get('subject'), 140)
            det = _txt(j.get('details'), 3000)
            kind = j.get('kind') if j.get('kind') in TICKET_KINDS else 'General question'
            pr = j.get('priority') if j.get('priority') in PRIORITIES else 'Normal'
            oid = _int(j.get('order_id'))
            if oid and not c.execute('select 1 from cust_orders where id=? and uid=?', (oid, uid)).fetchone():
                oid = 0
            if len(subj) < 3:
                return _bad(s, 'Please write a short subject (at least 3 letters).')
            if c.execute('select count(*) from cust_tickets where uid=? and created_at>?', (uid, time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(time.time() - 3600)))).fetchone()[0] >= 15:
                return _bad(s, 'Too many requests in the last hour. Please call us for urgent matters.', 429)
            cur = c.execute('insert into cust_tickets(uid,order_id,kind,subject,details,priority) values(?,?,?,?,?,?)', (uid, oid, kind, subj, det, pr))
            tid = cur.lastrowid
            if det:
                c.execute('insert into cust_msgs(ticket_id,uid,by_name,side,text) values(?,?,?,?,?)', (tid, uid, who, 'customer', det))
            _notify_staff(c, 'Customer %s: %s' % (kind.lower(), subj), who + ' · ' + pr, 'portal_ticket', tid)
            c.commit()
            G['aud'](uid, 'portal ticket', 'cust_tickets', tid, kind)
            return s.out({'ok': 1, 'id': tid})
        if p == '/api/cp/ticket/reply':
            tid = _int(j.get('id'))
            txt = _txt(j.get('text'), 3000)
            t = c.execute('select * from cust_tickets where id=? and uid=?', (tid, uid)).fetchone()
            if not t:
                return _bad(s, 'Request not found', 404)
            if len(txt) < 1:
                return _bad(s, 'Write a message first.')
            c.execute('insert into cust_msgs(ticket_id,uid,by_name,side,text) values(?,?,?,?,?)', (tid, uid, who, 'customer', txt))
            c.execute("update cust_tickets set updated_at=?,status=case when status in ('Resolved','Closed','Waiting for customer') then 'Open' else status end where id=?", (_now(), tid))
            _notify_staff(c, 'Customer reply: ' + t['subject'], who, 'portal_ticket', tid)
            c.commit()
            return s.out({'ok': 1})
        if p == '/api/cp/doc/decide':
            did = _int(j.get('id'))
            dec = j.get('decision')
            d = c.execute('select * from cust_docs where id=? and uid=?', (did, uid)).fetchone()
            if not d or not d['needs_approval']:
                return _bad(s, 'Nothing to approve here.', 404)
            if dec not in ('Approved', 'Changes requested'):
                return _bad(s, 'Invalid choice')
            note = _txt(j.get('note'), 600)
            if dec == 'Changes requested' and len(note) < 3:
                return _bad(s, 'Please tell us what to change.')
            c.execute('update cust_docs set approval=?,approval_note=?,decided_at=? where id=?', (dec, note, _now(), did))
            _notify_staff(c, 'Drawing %s: %s' % (dec.lower(), d['title']), who + (' · ' + note if note else ''), 'portal_drawing', did, ('Sales', 'Design'))
            c.commit()
            G['aud'](uid, 'portal drawing ' + dec.lower(), 'cust_docs', did, '')
            return s.out({'ok': 1})
        if p == '/api/cp/profile':
            c.execute('update cust set contact=?,phone=?,email=? where uid=?', (_txt(j.get('contact'), 80), _txt(j.get('phone'), 30), _txt(j.get('email'), 120), uid))
            c.commit()
            return s.out({'ok': 1})
        if p == '/api/cp/feedback':
            try:
                rt = max(1, min(5, int(j.get('rating', 5))))
            except Exception:
                rt = 5
            typ = j.get('type') if j.get('type') in ('Feedback', 'Complaint', 'Appreciation') else 'Feedback'
            det = _txt(j.get('details'), 1500)
            d = {'Customer': who, 'Date': time.strftime('%Y-%m-%d'), 'Type': typ, 'Rating': str(rt), 'Details': det,
                 'Area': _txt(j.get('area') or 'Overall', 40), 'Status': 'Open', 'Department': 'Quality', '_dept': 'Quality',
                 '_pub': 1, 'Email': cu['email'], '_portal': uid}
            c.execute('insert into r(m,d,t) values(?,?,?)', ('cust', json.dumps(d, ensure_ascii=False), time.strftime('%Y-%m-%d %H:%M')))
            _notify_staff(c, 'Customer %s %d/5' % (typ.lower(), rt), who, 'portal_feedback', 0, ('Quality', 'Sales'))
            c.commit()
            return s.out({'ok': 1})
        return _bad(s, 'Not found', 404)
    finally:
        c.close()


# ------------------------------------------------------------------ staff side
def cpa_get(s, p, q, w):
    pm = perms(w)
    if not pm['view']:
        return _bad(s, 'Your department does not use the customer portal.', 403)
    c = G['db']()
    try:
        if p == '/api/cpa/chatlog':
            if w['role'] != 'owner':
                return _bad(s, 'Owner only.', 403)
            names = {r['uid']: r['company'] for r in c.execute('select uid,company from cust')}
            L = [dict(r, a_name=names.get(r['a'], r['a']), b_name=names.get(r['b'], r['b'])) for r in c.execute('select * from cp_chat order by id desc limit 300')]
            return s.out({'msgs': L})
        if p == '/api/cpa/list':
            custs = [dict(r) for r in c.execute('select * from cust order by company collate nocase')]
            orders = [_order_view(r) for r in c.execute('select * from cust_orders order by id desc limit 600')]
            if not (w['role'] == 'owner' or w.get('dept') in ('Sales', 'Accounts')):
                for o in orders:
                    o['value'] = 0
            ups = [dict(r) for r in c.execute('select * from cust_updates order by id desc limit 80')]
            docs = [{k: v for k, v in dict(r).items() if k != 'file_sn'} for r in c.execute('select * from cust_docs order by id desc limit 600')]
            inv = []
            if pm['invoice']:
                inv = [dict(r) for r in c.execute('select * from cust_invoices order by id desc limit 600')]
                for i in inv:
                    i['balance'] = round(i['amount'] - i['paid'], 2)
            tks = [dict(r) for r in c.execute('select * from cust_tickets order by (status in (\'Resolved\',\'Closed\')) asc, id desc limit 400')]
            return s.out({'perms': pm, 'customers': custs, 'orders': orders, 'updates': ups, 'docs': docs, 'invoices': inv,
                          'tickets': tks, 'stages': STAGES, 'doc_cats': DOC_CATS, 'ticket_status': TICKET_STATUS})
        if p == '/api/cpa/ticket':
            tid = _int((q.get('id') or ['0'])[0])
            t = c.execute('select * from cust_tickets where id=?', (tid,)).fetchone()
            if not t:
                return _bad(s, 'Request not found', 404)
            m = [dict(r) for r in c.execute('select id,by_name,side,text,at from cust_msgs where ticket_id=? order by id', (tid,))]
            return s.out({'ticket': dict(t), 'msgs': m})
        if p == '/api/cpa/doc':
            did = _int((q.get('id') or ['0'])[0])
            d = c.execute('select * from cust_docs where id=?', (did,)).fetchone()
            if not d or not d['file_sn']:
                return _bad(s, 'File not found', 404)
            fp = os.path.join(G['F'], os.path.basename(d['file_sn']))
            if not os.path.isfile(fp):
                return _bad(s, 'File not found', 404)
            from urllib.parse import quote
            return s.out(open(fp, 'rb').read(), 'application/octet-stream', x={
                'Content-Disposition': "attachment; filename*=UTF-8''" + quote(d['file_name'] or 'document')})
        return _bad(s, 'Not found', 404)
    finally:
        c.close()


UID_RE = re.compile(r'^[a-z0-9][a-z0-9._-]{2,29}$')


def cpa_post(s, p, q, b, w):
    pm = perms(w)
    if not pm['view']:
        return _bad(s, 'Your department does not use the customer portal.', 403)
    is_upload = p == '/api/cpa/doc'
    j = {}
    if not is_upload:
        try:
            j = json.loads(b or b'{}')
            assert isinstance(j, dict)
        except Exception:
            return _bad(s, 'Invalid request')
    c = G['db']()
    try:
        me = w.get('name') or w['uid']
        # ---------- accounts (owner only)
        if p == '/api/cpa/customer':
            if not pm['account']:
                return _bad(s, 'Only the Owner can create or change customer logins.', 403)
            a = j.get('a')
            uid = _txt(j.get('uid'), 30).lower()
            if a == 'add':
                pw = str(j.get('password') or '')
                company = _txt(j.get('company'), 100)
                if not UID_RE.match(uid) or uid in ('owner', 'admin', 'tv'):
                    return _bad(s, 'Login ID: 3-30 letters/numbers (you may use . _ -), e.g. tatapower or acme.pune')
                if len(company) < 2:
                    return _bad(s, 'Enter the customer company name.')
                if len(pw) < 8 or not re.search(r'[A-Za-z]', pw) or not re.search(r'\d', pw):
                    return _bad(s, 'Password: at least 8 characters with letters and numbers.')
                if c.execute('select 1 from u where uid=?', (uid,)).fetchone():
                    return _bad(s, 'That login ID is already used. Choose another.')
                email = _txt(j.get('email'), 120).lower()
                if email and not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email):
                    return _bad(s, 'The email address does not look right.')
                c.execute("insert into u(uid,pw,name,dept,role,email,status) values(?,?,?,?,?,?,?)",
                          (uid, G['pw_hash'](pw), company, 'Customer', 'customer', email, 'active'))
                c.execute('insert into cust(uid,company,contact,phone,email,gst,address,city,created_by,ctype) values(?,?,?,?,?,?,?,?,?,?)',
                          (uid, company, _txt(j.get('contact'), 80), _txt(j.get('phone'), 30), email, _txt(j.get('gst'), 20).upper(),
                           _txt(j.get('address'), 250), _txt(j.get('city'), 60), w['uid'], 'Supplier' if j.get('ctype') == 'Supplier' else 'Customer'))
                c.commit()
                G['aud'](w['uid'], 'customer login created', 'cust', uid, company)
                return s.out({'ok': 1})
            row = c.execute('select * from cust where uid=?', (uid,)).fetchone()
            if not row:
                return _bad(s, 'Customer not found', 404)
            if a == 'edit':
                c.execute('update cust set company=?,contact=?,phone=?,email=?,gst=?,address=?,city=?,ctype=? where uid=?',
                          (_txt(j.get('company'), 100) or row['company'], _txt(j.get('contact'), 80), _txt(j.get('phone'), 30),
                           _txt(j.get('email'), 120).lower(), _txt(j.get('gst'), 20).upper(), _txt(j.get('address'), 250), _txt(j.get('city'), 60), 'Supplier' if j.get('ctype') == 'Supplier' else row['ctype'] if 'ctype' in row.keys() else 'Customer', uid))
                c.execute('update u set name=? where uid=? and role=?', (_txt(j.get('company'), 100) or row['company'], uid, 'customer'))
            elif a == 'pw':
                pw = str(j.get('password') or '')
                if len(pw) < 8 or not re.search(r'[A-Za-z]', pw) or not re.search(r'\d', pw):
                    return _bad(s, 'Password: at least 8 characters with letters and numbers.')
                c.execute('update u set pw=? where uid=? and role=?', (G['pw_hash'](pw), uid, 'customer'))
            elif a == 'status':
                st = 'Active' if j.get('status') == 'Active' else 'Disabled'
                c.execute('update cust set status=? where uid=?', (st, uid))
            elif a == 'del':
                for t in ('cust_orders', 'cust_updates', 'cust_docs', 'cust_invoices'):
                    c.execute('delete from %s where uid=?' % t, (uid,))
                c.execute('delete from cust_msgs where uid=? or ticket_id in (select id from cust_tickets where uid=?)', (uid, uid))
                c.execute('delete from cust_tickets where uid=?', (uid,))
                c.execute('delete from cust where uid=?', (uid,))
                c.execute("delete from u where uid=? and role='customer'", (uid,))
                c.execute('delete from dept_notifs where uid=?', (uid,))
            else:
                return _bad(s, 'Invalid action')
            c.commit()
            if a in ('pw', 'status', 'del'):
                for t in [t for t, v in G['UT'].items() if v['uid'] == uid]:
                    G['UT'].pop(t, None)
            G['aud'](w['uid'], 'customer login ' + str(a), 'cust', uid, '')
            return s.out({'ok': 1})
        # ---------- orders
        if p == '/api/cpa/order':
            if not pm['order']:
                return _bad(s, 'Only Owner or Sales can create or edit customer orders.', 403)
            uid = _txt(j.get('uid'), 30).lower()
            if not _cust_row(c, uid):
                return _bad(s, 'Choose a customer first.')
            title = _txt(j.get('title'), 140)
            if len(title) < 3:
                return _bad(s, 'Enter the order / project name.')
            try:
                vals = (_txt(j.get('order_no'), 40), title, _txt(j.get('product'), 100), _txt(j.get('site'), 150), _txt(j.get('spec'), 600),
                        _txt(j.get('qty'), 30), _txt(j.get('po_no'), 40), _date(j.get('po_date')), _date(j.get('due_date')),
                        _num(j.get('value')), _txt(j.get('note'), 600))
            except ValueError:
                return _bad(s, 'Dates must be in YYYY-MM-DD format.')
            oid = _int(j.get('id'))
            if oid:
                if not c.execute('select 1 from cust_orders where id=? and uid=?', (oid, uid)).fetchone():
                    return _bad(s, 'Order not found', 404)
                c.execute('update cust_orders set order_no=?,title=?,product=?,site=?,spec=?,qty=?,po_no=?,po_date=?,due_date=?,value=?,note=?,updated_at=? where id=?',
                          vals + (_now(), oid))
            else:
                no = vals[0] or ('SPE-%s-%03d' % (time.strftime('%y%m'), c.execute('select count(*) from cust_orders').fetchone()[0] + 1))
                cur = c.execute('insert into cust_orders(order_no,title,product,site,spec,qty,po_no,po_date,due_date,value,note,uid,created_by) values(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                                (no,) + vals[1:] + (uid, w['uid']))
                oid = cur.lastrowid
                c.execute('insert into cust_updates(order_id,uid,stage,text,by_name) values(?,?,?,?,?)', (oid, uid, 0, 'Your order has been confirmed. Thank you!', me))
                _notify_customer(c, uid, 'New order added: ' + title, no, 'portal_order', oid)
            c.commit()
            G['aud'](w['uid'], 'portal order save', 'cust_orders', oid, title)
            return s.out({'ok': 1, 'id': oid})
        if p == '/api/cpa/order/stage':
            if not pm['stage']:
                return _bad(s, 'Your department cannot update order progress.', 403)
            oid = _int(j.get('id'))
            o = c.execute('select * from cust_orders where id=?', (oid,)).fetchone()
            if not o:
                return _bad(s, 'Order not found', 404)
            st = _int(j.get('stage'), o['stage'])
            if st < 0 or st > len(STAGES):
                return _bad(s, 'Invalid stage')
            hold = 1 if j.get('hold') else 0
            txt = _txt(j.get('text'), 400)
            if not txt:
                txt = ('Completed: ' + STAGES[st - 1]) if st > o['stage'] and st > 0 else ('Moved back to: ' + STAGES[st] if st < o['stage'] and st < len(STAGES) else
                       ('Order put on hold.' if hold and not o['hold'] else ('Order resumed.' if o['hold'] and not hold else 'Update added.')))
            c.execute('update cust_orders set stage=?,hold=?,updated_at=? where id=?', (st, hold, _now(), oid))
            c.execute('insert into cust_updates(order_id,uid,stage,text,by_name) values(?,?,?,?,?)', (oid, o['uid'], st, txt, me))
            _notify_customer(c, o['uid'], o['title'] + ': ' + (STAGES[st - 1] + ' done' if 0 < st <= len(STAGES) and st > o['stage'] else 'update'), txt, 'portal_order', oid)
            c.commit()
            G['aud'](w['uid'], 'portal order stage', 'cust_orders', oid, str(st))
            return s.out({'ok': 1})
        if p == '/api/cpa/order/delete':
            if not pm['order']:
                return _bad(s, 'Only Owner or Sales can delete orders.', 403)
            oid = _int(j.get('id'))
            c.execute('delete from cust_updates where order_id=?', (oid,))
            c.execute('update cust_docs set order_id=0 where order_id=?', (oid,))
            c.execute('update cust_invoices set order_id=0 where order_id=?', (oid,))
            c.execute('update cust_tickets set order_id=0 where order_id=?', (oid,))
            c.execute('delete from cust_orders where id=?', (oid,))
            c.commit()
            G['aud'](w['uid'], 'portal order delete', 'cust_orders', oid, '')
            return s.out({'ok': 1})
        # ---------- documents (raw upload: /api/cpa/doc?uid=&order=&title=&cat=&n=&appr=1)
        if is_upload:
            if not pm['doc']:
                return _bad(s, 'Your department cannot upload customer documents.', 403)
            uid = _txt((q.get('uid') or [''])[0], 30).lower()
            if not _cust_row(c, uid):
                return _bad(s, 'Choose a customer first.')
            if len(b) > 25 * 1024 * 1024:
                return _bad(s, 'File too big (max 25 MB).', 413)
            if not b:
                return _bad(s, 'Choose a file first.')
            fname = os.path.basename(_txt((q.get('n') or ['document'])[0], 120).replace('\\', '/')) or 'document'
            title = _txt((q.get('title') or [''])[0], 140) or fname
            cat = (q.get('cat') or ['Other'])[0]
            cat = cat if cat in DOC_CATS else 'Other'
            oid = _int((q.get('order') or ['0'])[0])
            if oid and not c.execute('select 1 from cust_orders where id=? and uid=?', (oid, uid)).fetchone():
                oid = 0
            appr = 1 if (q.get('appr') or ['0'])[0] == '1' else 0
            sn = 'cp_' + secrets.token_hex(6) + '_' + re.sub(r'[^A-Za-z0-9._-]', '_', fname)[:80]
            with open(os.path.join(G['F'], sn), 'wb') as f:
                f.write(b)
            cur = c.execute('insert into cust_docs(uid,order_id,title,category,file_name,file_sn,needs_approval,by_name) values(?,?,?,?,?,?,?,?)',
                            (uid, oid, title, cat, fname, sn, appr, me))
            _notify_customer(c, uid, ('Please approve: ' if appr else 'New document: ') + title, cat, 'portal_doc', cur.lastrowid)
            c.commit()
            G['aud'](w['uid'], 'portal doc upload', 'cust_docs', cur.lastrowid, title)
            return s.out({'ok': 1, 'id': cur.lastrowid})
        if p == '/api/cpa/doc/delete':
            if not pm['doc']:
                return _bad(s, 'Your department cannot delete customer documents.', 403)
            d = c.execute('select * from cust_docs where id=?', (_int(j.get('id')),)).fetchone()
            if d:
                try:
                    os.remove(os.path.join(G['F'], os.path.basename(d['file_sn'])))
                except OSError:
                    pass
                c.execute('delete from cust_docs where id=?', (d['id'],))
                c.commit()
            return s.out({'ok': 1})
        if p == '/api/cpa/doc/reset':
            if not pm['doc']:
                return _bad(s, 'Your department cannot change documents.', 403)
            c.execute("update cust_docs set approval='',approval_note='',decided_at='' where id=?", (_int(j.get('id')),))
            c.commit()
            return s.out({'ok': 1})
        # ---------- invoices
        if p == '/api/cpa/invoice':
            if not pm['invoice']:
                return _bad(s, 'Only Owner, Accounts or Sales can add invoices.', 403)
            uid = _txt(j.get('uid'), 30).lower()
            if not _cust_row(c, uid):
                return _bad(s, 'Choose a customer first.')
            no = _txt(j.get('inv_no'), 40)
            if not no:
                return _bad(s, 'Enter the invoice number.')
            try:
                idt, ddt = _date(j.get('inv_date')) or time.strftime('%Y-%m-%d'), _date(j.get('due_date'))
            except ValueError:
                return _bad(s, 'Dates must be in YYYY-MM-DD format.')
            amt, paid = _num(j.get('amount')), _num(j.get('paid'))
            if amt <= 0 or paid < 0 or paid > amt:
                return _bad(s, 'Amount must be above 0 and paid cannot be more than the amount.')
            oid = _int(j.get('order_id'))
            if oid and not c.execute('select 1 from cust_orders where id=? and uid=?', (oid, uid)).fetchone():
                oid = 0
            iid = _int(j.get('id'))
            if iid:
                c.execute('update cust_invoices set order_id=?,inv_no=?,inv_date=?,due_date=?,amount=?,paid=?,note=? where id=? and uid=?',
                          (oid, no, idt, ddt, amt, paid, _txt(j.get('note'), 300), iid, uid))
            else:
                cur = c.execute('insert into cust_invoices(uid,order_id,inv_no,inv_date,due_date,amount,paid,note,created_by) values(?,?,?,?,?,?,?,?,?)',
                                (uid, oid, no, idt, ddt, amt, paid, _txt(j.get('note'), 300), w['uid']))
                iid = cur.lastrowid
                _notify_customer(c, uid, 'New invoice ' + no, 'Amount: %.2f' % amt, 'portal_invoice', iid)
            c.commit()
            G['aud'](w['uid'], 'portal invoice save', 'cust_invoices', iid, no)
            return s.out({'ok': 1, 'id': iid})
        if p == '/api/cpa/invoice/delete':
            if not pm['invoice']:
                return _bad(s, 'Only Owner, Accounts or Sales can delete invoices.', 403)
            c.execute('delete from cust_invoices where id=?', (_int(j.get('id')),))
            c.commit()
            return s.out({'ok': 1})
        # ---------- tickets
        if p in ('/api/cpa/ticket/reply', '/api/cpa/ticket/status'):
            if not pm['ticket']:
                return _bad(s, 'Your department cannot answer customer requests.', 403)
            tid = _int(j.get('id'))
            t = c.execute('select * from cust_tickets where id=?', (tid,)).fetchone()
            if not t:
                return _bad(s, 'Request not found', 404)
            if p.endswith('/status'):
                st = j.get('status')
                if st not in TICKET_STATUS:
                    return _bad(s, 'Invalid status')
                c.execute('update cust_tickets set status=?,updated_at=? where id=?', (st, _now(), tid))
                _notify_customer(c, t['uid'], 'Request %s: %s' % (st.lower(), t['subject']), '', 'portal_ticket', tid)
            else:
                txt = _txt(j.get('text'), 3000)
                if not txt:
                    return _bad(s, 'Write a reply first.')
                c.execute('insert into cust_msgs(ticket_id,uid,by_name,side,text) values(?,?,?,?,?)', (tid, t['uid'], me, 'skyline', txt))
                st = j.get('status') if j.get('status') in TICKET_STATUS else ('In progress' if t['status'] == 'Open' else t['status'])
                c.execute('update cust_tickets set status=?,updated_at=? where id=?', (st, _now(), tid))
                _notify_customer(c, t['uid'], 'Skyline replied: ' + t['subject'], txt[:200], 'portal_ticket', tid)
            c.commit()
            return s.out({'ok': 1})
        return _bad(s, 'Not found', 404)
    finally:
        c.close()


# ------------------------------------------------------------------ router used by server_production.py
def customer_allowed(p):
    return p.startswith('/api/cp/') or p in ('/api/me', '/api/mypw', '/api/logout', '/api/ping', '/api/pubdepts')


def route(s, p, q, b, w, post):
    """Return True when the request was handled here."""
    if p.startswith('/api/cp/'):
        if w['role'] != 'customer':
            s.out({'e': 'Customer login required'}, code=403)
            return True
        (cp_post(s, p, q, b, w) if post else cp_get(s, p, q, w))
        return True
    if p.startswith('/api/cpa/'):
        if w['role'] in ('tv', 'customer'):
            s.out({'e': 'denied'}, code=403)
            return True
        (cpa_post(s, p, q, b, w) if post else cpa_get(s, p, q, w))
        return True
    return False
