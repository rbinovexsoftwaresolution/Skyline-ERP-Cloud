"""Skyline ERP v1.4 - first-run owner sign-up, onboarding checklist and realtime dashboard feed.

Standard library only. server.py / server_production.py call attach(globals()) once and then use:
  SL.get(s,p,q)            public  GET  /api/setup/status
  SL.signup(s,body)        public  POST /api/setup/owner     (needs the preloaded setup key)
  SL.live(s,w,q)           authed  GET  /api/live            (Server-Sent Events, pushes changes instantly)
  SL.snapshot_http(s,w)    authed  GET  /api/live/snapshot   (plain JSON fallback for polling)
  SL.onboarding_get(s,w)   owner   GET  /api/onboarding
  SL.onboarding_post(s,w,b) owner  POST /api/onboarding
"""
import os, re, json, time, secrets, hmac, threading

G = {}                      # the server module's globals (db, gs, ss, pw_hash, aud, ...)
VER = 0                     # bumped after every POST: wakes every open live stream at once
COND = threading.Condition()
PRES = {}                   # uid -> {uid,name,dept,role,t}  (who has the app open right now)
OWN = {'name': 'Owner'}
CACHE = {}
SIGNUP_LOCK = threading.Lock()
ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'   # no 0/O/1/I confusion


def attach(g):
    global G
    G = g          # live reference: functions defined later in server.py become visible too


# ------------------------------------------------------------------ setup key
def key_path():
    return os.path.join(G['B'], 'setup_key.txt')


def new_key():
    k = '-'.join(''.join(secrets.choice(ALPHABET) for _ in range(4)) for _ in range(3))
    return 'SKY-' + k


def norm(k):
    return re.sub(r'[^A-Z0-9]', '', str(k or '').upper())


def read_key(create=True):
    """The preloaded setup key: env SKYLINE_SETUP_KEY, else first line of setup_key.txt.
    If neither exists on a fresh install a unique key is generated and saved."""
    k = os.environ.get('SKYLINE_SETUP_KEY', '').strip()
    if k:
        return k
    p = key_path()
    try:
        for line in open(p, encoding='utf-8'):
            line = line.strip()
            if line and not line.startswith('#'):
                return line
    except OSError:
        pass
    if not create:
        return ''
    k = new_key()
    write_key(k)
    return k


def write_key(k):
    with open(key_path(), 'w', encoding='utf-8') as f:
        f.write(k + '\n# Skyline ERP owner SETUP KEY. Type it once on the first-run sign-up page.\n'
                    '# It is deleted automatically as soon as the owner account is created.\n')


# ------------------------------------------------------------------ owner state
def owner_ready(c=None):
    own = c is None
    c = c or G['db']()
    try:
        return bool(G['gs'](c, 'pw'))
    finally:
        if own:
            c.close()


def refresh_owner():
    c = G['db']()
    try:
        OWN['name'] = G['gs'](c, 'owner_name') or 'Owner'
    finally:
        c.close()


def owner_name():
    return OWN['name']


def after_init():
    """Called after init(): migrate the old factory password away, honour the unattended-install
    variable, load the owner's name and make sure a setup key exists while sign-up is open."""
    c = G['db']()
    try:
        boot = os.environ.get('SKYLINE_BOOTSTRAP_PW', '')
        cur = G['gs'](c, 'pw')
        if cur and not boot and G['pw_check'](cur, 'admin123'):
            # old builds shipped a known default password: close that door, keep all records
            c.execute("delete from s where k in ('pw','totp')"); c.commit()
            cur = ''
            print('SECURITY: the old factory owner password was removed. Create the owner account on first open.')
        if not cur and boot:
            G['ss'](c, 'pw', G['pw_hash'](boot))
            if not G['gs'](c, 'owner_name'):
                G['ss'](c, 'owner_name', 'Owner')
            cur = 'x'
        if not cur:
            k = read_key()
            print('')
            print('  FIRST RUN - open the app in your browser and create the Owner account.')
            print('  Setup key: %s   (also saved in %s)' % (k, key_path()))
            print('')
    finally:
        c.close()
    _restore_cfg()
    refresh_owner()


def _restore_cfg():
    """v1.5.0: company / owner name live in the database; write them back into web/config.json (disk may be fresh)."""
    c = G['db']()
    try:
        raw = G['gs'](c, 'cfg_json')
    finally:
        c.close()
    if not raw:
        return
    try:
        new = json.loads(raw)
        cp = os.path.join(G['W'], 'config.json')
        try:
            cur = json.load(open(cp, encoding='utf-8'))
        except Exception:
            cur = {}
        cur.update(new)
        tmp = cp + '.tmp'
        with open(tmp, 'w', encoding='utf-8') as f:
            json.dump(cur, f, indent=1, ensure_ascii=False)
        os.replace(tmp, cp)
    except Exception:
        pass


# ------------------------------------------------------------------ presence + change signal
def seen(w):
    if not w or w.get('role') in ('tv', 'customer'):
        return
    PRES[w['uid']] = {'uid': w['uid'], 'name': w.get('name') or w['uid'], 'dept': w.get('dept', ''),
                      'role': w['role'], 't': time.time()}


def online():
    now = time.time()
    for k in [k for k, v in PRES.items() if now - v['t'] > 75]:
        PRES.pop(k, None)
    return sorted(({'uid': v['uid'], 'name': v['name'], 'dept': v['dept'], 'role': v['role']}
                   for v in PRES.values()), key=lambda x: (x['role'] != 'owner', x['name'].lower()))


def bump():
    global VER
    with COND:
        VER += 1
        COND.notify_all()


# ------------------------------------------------------------------ public endpoints
def get(s, p, q):
    if p == '/api/setup/status':
        ready = owner_ready()
        hint = ''
        if not ready:
            read_key()   # make sure a key exists
            hint = 'setup_key.txt (QMS_Project folder) or the SETUP KEY sheet that came with your zip'
        cfg = {}
        try:
            cfg = json.load(open(os.path.join(G['W'], 'config.json'), encoding='utf-8'))
        except Exception:
            pass
        return s.out({'open': not ready, 'key_hint': hint, 'company': cfg.get('company', ''),
                      'owner': cfg.get('owner', '')})
    return s.out({'e': 'Not found'}, code=404)


def check(s, b):
    """Step 1 of the sign-up page: is the preloaded setup key right? (no account is created here)"""
    ip = G['cip'](s)
    if not G['rate']('setupchk:' + ip, 20, 600):
        return s.out({'e': 'Too many attempts. Please wait a few minutes.'}, code=429)
    try:
        j = json.loads(b or b'{}')
    except Exception:
        return s.out({'e': 'Invalid request'}, code=400)
    if owner_ready():
        return s.out({'e': 'The owner account already exists. Please sign in.'}, code=409)
    want = norm(read_key())
    if not want or not hmac.compare_digest(want.encode(), norm(j.get('key')).encode()):
        G['aud']('setup', 'owner signup: wrong setup key', '', '', ip)
        return s.out({'e': 'That setup key is not correct.'}, code=403)
    return s.out({'ok': 1})


def _clean(x, n):
    return re.sub(r'[\x00-\x1f<>]', '', str(x or '')).strip()[:n]


def signup(s, b):
    ip = G['cip'](s)
    if not G['rate']('setup:' + ip, 10, 600):
        return s.out({'e': 'Too many attempts. Please wait a few minutes.'}, code=429)
    try:
        j = json.loads(b or b'{}')
        assert isinstance(j, dict)
    except Exception:
        return s.out({'e': 'Invalid request'}, code=400)
    with SIGNUP_LOCK:
        if owner_ready():
            return s.out({'e': 'The owner account already exists. Please sign in.'}, code=409)
        want = norm(read_key())
        if not want or not hmac.compare_digest(want.encode(), norm(j.get('key')).encode()):
            G['aud']('setup', 'owner signup: wrong setup key', '', '', ip)
            return s.out({'e': 'That setup key is not correct. Check setup_key.txt or the SETUP KEY sheet.'}, code=403)
        name = _clean(j.get('name'), 60)
        company = _clean(j.get('company'), 80)
        title = _clean(j.get('title'), 60) or 'Owner'
        email = _clean(j.get('email'), 120).lower()
        phone = _clean(j.get('phone'), 30)
        prefix = j.get('prefix') if j.get('prefix') in ('', 'Mister', 'Madam', 'Doctor') else ''
        pw = str(j.get('password') or '')
        if len(name) < 2:
            return s.out({'e': 'Please enter your full name.'}, code=400)
        if len(company) < 2:
            return s.out({'e': 'Please enter your company name.'}, code=400)
        if email and not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email):
            return s.out({'e': 'That email address does not look right.'}, code=400)
        if len(pw) < 8 or not re.search(r'[A-Za-z]', pw) or not re.search(r'\d', pw):
            return s.out({'e': 'Password must be at least 8 characters with letters and numbers.'}, code=400)
        if pw.lower() in ('admin123', 'password1', '12345678a', 'qwerty123') or pw.lower() == name.lower():
            return s.out({'e': 'That password is too easy to guess. Please choose another.'}, code=400)
        c = G['db']()
        try:
            ss = G['ss']
            ss(c, 'pw', G['pw_hash'](pw))
            ss(c, 'totp', '')
            ss(c, 'owner_name', name)
            ss(c, 'owner_title', title)
            ss(c, 'owner_contact', email)
            ss(c, 'owner_phone', phone)
            ss(c, 'company_name', company)
            ss(c, 'setup_done', time.strftime('%Y-%m-%d %H:%M:%S'))
            ss(c, 'onb', json.dumps({}))
        finally:
            c.close()
        # company + owner name appear on the login page, TV display and greetings
        cp = os.path.join(G['W'], 'config.json')
        try:
            cfg = json.load(open(cp, encoding='utf-8'))
        except Exception:
            cfg = {}
        cfg.update({'company': company, 'owner': name, 'ownerTitle': title, 'ownerPrefix': prefix})
        try:
            tmp = cp + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(cfg, f, indent=1, ensure_ascii=False)
            os.replace(tmp, cp)
        except OSError:
            pass
        # one-time key: retire it
        try:
            os.remove(key_path())
            with open(os.path.join(G['B'], 'setup_key.USED.txt'), 'w', encoding='utf-8') as f:
                f.write('Owner account created on %s. The setup key was used and deleted.\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
        except OSError:
            pass
        try:   # keep the company / owner name inside the database too, so a cloud restart (fresh disk) can put config.json back
            c2 = G['db']()
            G['ss'](c2, 'cfg_json', json.dumps({k: cfg.get(k, '') for k in ('company', 'owner', 'ownerTitle', 'ownerPrefix')}, ensure_ascii=False))
            c2.close()
        except Exception:
            pass
        refresh_owner()
        t = secrets.token_hex(16)
        G['T'].add(t)
        G['TX'][t] = time.time() + 43200
        G['aud']('owner', 'owner account created', '', '', ip)
    bump()
    return s.out({'t': t, 'name': name, 'prefix': prefix, 'company': company})


# ------------------------------------------------------------------ live snapshot
def _erp_kpis(c):
    rows = {}
    for r in c.execute("select m,d from r where m in ('acc','pm','crm','inv','qc','risk','ncr','apr','pur')"):
        try:
            rows.setdefault(r['m'], []).append(json.loads(r['d']))
        except Exception:
            pass
    num = lambda v: float(str(v or 0).replace(',', '') or 0) if re.match(r'^-?[\d,]*\.?\d+$', str(v or '0').strip() or '0') else 0.0
    today = time.strftime('%Y-%m-%d')
    acc = rows.get('acc', [])
    rev = sum(num(x.get('Amount')) for x in acc if x.get('Type') == 'Income')
    exp = sum(num(x.get('Amount')) for x in acc if x.get('Type') == 'Expense')
    pm = rows.get('pm', [])
    delayed = [x for x in pm if x.get('Status') == 'Delayed' or (x.get('End') and x.get('End') < today and x.get('Status') != 'Completed')]
    active = [x for x in pm if x.get('Status') not in ('Completed', 'Closed')]
    crm = rows.get('crm', [])
    pend = [x for x in rows.get('apr', []) if x.get('Status') == 'Pending'] + \
           [x for x in rows.get('pur', []) if x.get('Status') == 'Pending Approval']
    alerts = len(delayed) + sum(1 for x in rows.get('inv', []) if x.get('Status') and x.get('Status') != 'OK') + \
        sum(1 for x in rows.get('qc', []) if x.get('Result') in ('Fail', 'Hold')) + \
        sum(1 for x in rows.get('risk', []) if x.get('Status') == 'Open')
    return {'revenue': round(rev), 'expenses': round(exp), 'profit': round(rev - exp),
            'projects': len(pm), 'active_projects': len(active), 'delayed_projects': len(delayed),
            'open_leads': sum(1 for x in crm if x.get('Stage') not in ('Won', 'Lost')),
            'won_orders': sum(1 for x in crm if x.get('Stage') == 'Won'),
            'erp_approvals': len(pend), 'alerts': alerts,
            'open_ncr': sum(1 for x in rows.get('ncr', []) if str(x.get('Status', '')).lower() not in ('closed', 'done', 'completed'))}


def _common(role, dept):
    key = (role in ('owner', 'hr'), dept if role not in ('owner', 'hr') else '*', role == 'owner')
    hit = CACHE.get(key)
    if hit and hit[0] == VER and time.time() - hit[1] < 10:
        return hit[2]
    c = G['db']()
    try:
        G['dept_init'](c)
        wide = role in ('owner', 'hr')
        scope = G['pdepts']() if wide else [dept]
        tiles = [G['dept_summary'](c, d) for d in scope]
        tot = {k: sum(x.get(k, 0) for x in tiles) for k in
               ('open', 'pending_approvals', 'today_reports', 'week_reports', 'month_reports', 'meetings', 'incoming_meetings')}
        q = "select id,dept,kind,title,status,approval_status,priority,created_by,created_at from dept_items where is_demo=0 %s order by id desc limit 12"
        recent = [dict(x) for x in (c.execute(q % '', ()) if wide else c.execute(q % 'and dept=?', (dept,)))]
        d = {'tiles': tiles, 'totals': tot, 'recent': recent, 'wide': wide}
        if role == 'owner':
            d['erp'] = _erp_kpis(c)
            today = time.strftime('%Y-%m-%d')
            d['md'] = {'open': c.execute("select count(*) from md_work where status not in ('Done','Decided','Cancelled')").fetchone()[0],
                       'overdue': c.execute("select count(*) from md_work where kind!='decision' and due_date!='' and due_date<? and status not in ('Done','Decided','Cancelled')", (today,)).fetchone()[0]}
            d['pending_logins'] = c.execute("select count(*) from u where status='pending'").fetchone()[0]
            d['users'] = c.execute('select count(*) from u').fetchone()[0]
            d['activity'] = [dict(x) for x in c.execute("select ts,uid,act,m,rid from a order by id desc limit 14")]
        CACHE[key] = (VER, time.time(), d)
        return d
    finally:
        c.close()


def build(w):
    d = dict(_common(w['role'], w.get('dept', '')))
    c = G['db']()
    try:
        d['unread'] = c.execute('select count(*) from dept_notifs where uid=? and is_read=0', (w['uid'],)).fetchone()[0]
    except Exception:
        d['unread'] = 0
    finally:
        c.close()
    d['online'] = online() if w['role'] in ('owner', 'hr') else len(online())
    d['me'] = {'uid': w['uid'], 'name': w.get('name', ''), 'role': w['role']}
    return d


def snapshot_http(s, w):
    if w['role'] == 'tv':
        return s.out({'e': 'denied'}, code=403)
    seen(w)
    d = build(w)
    d['server_time'] = time.strftime('%Y-%m-%d %H:%M:%S')
    return s.out(d)


def live(s, w, q):
    """Server-Sent Events: sends a fresh snapshot only when something changed (instantly after any
    save), plus a small keep-alive. The browser reconnects by itself if the link drops."""
    if w['role'] == 'tv':
        return s.out({'e': 'denied'}, code=403)
    s._sent = True
    s.send_response(200)
    for k, v in (('Content-Type', 'text/event-stream; charset=utf-8'), ('Cache-Control', 'no-store'),
                 ('X-Accel-Buffering', 'no'), ('X-Content-Type-Options', 'nosniff'), ('Connection', 'close')):
        s.send_header(k, v)
    s.end_headers()
    last, lastsend, t0, seen_ver = None, 0.0, time.time(), -1
    try:
        s.wfile.write(b'retry: 3000\n\n'); s.wfile.flush()
        while time.time() - t0 < 600:
            w2 = G['who'](s, q)
            if not w2:
                s.wfile.write(b'event: bye\ndata: {"e":"auth"}\n\n'); s.wfile.flush(); return
            seen(w2)
            d = build(w2)
            js = json.dumps(d, separators=(',', ':'), sort_keys=True, ensure_ascii=False)
            now = time.time()
            if js != last:
                d['server_time'] = time.strftime('%Y-%m-%d %H:%M:%S')
                s.wfile.write(('event: snap\ndata: ' + json.dumps(d, separators=(',', ':'), ensure_ascii=False) + '\n\n').encode('utf-8'))
                s.wfile.flush(); last = js; lastsend = now
            elif now - lastsend > 15:
                s.wfile.write(b': ping\n\n'); s.wfile.flush(); lastsend = now
            with COND:
                seen_ver = VER
                COND.wait_for(lambda: VER != seen_ver, timeout=3)
    except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
        return


# ------------------------------------------------------------------ onboarding checklist
def _steps(c):
    flags = {}
    try:
        flags = json.loads(G['gs'](c, 'onb') or '{}')
    except Exception:
        pass
    mail = {}
    try:
        mail = json.loads(G['gs'](c, 'mail') or '{}')
    except Exception:
        pass
    users = c.execute("select count(*) from u where role in ('emp','hr','dept_owner')").fetchone()[0]
    work = c.execute('select count(*) from dept_items where is_demo=0').fetchone()[0]
    fb = bool(G['_fbcfg']()) if '_fbcfg' in G else False
    steps = [
        ('account', 'Owner account created', True, '', 'Done at sign-up.'),
        ('depts', 'Review your departments', bool(flags.get('depts')), 'departments',
         'Keep the ones you use, switch off the rest, add your own.'),
        ('team', 'Create your first team login', users > 0, 'users',
         'A Department Owner or HR login so work can start flowing.'),
        ('mail', 'Connect email sending', bool(mail.get('host')) or bool(os.environ.get('BREVO_API_KEY')), 'gate',
         'Needed for approval mails and login codes (a Gmail App Password works free).'),
        ('otp', 'Turn on the owner email login code', bool(G['gs'](c, 'owner_email')), 'gate',
         'A 6-digit code is mailed every time the owner signs in from the internet.'),
        ('twofa', 'Turn on authenticator 2-step sign-in', bool(G['gs'](c, 'totp')), 'security',
         'Optional extra lock for the owner account.'),
        ('backup', 'Set up the free off-site Firebase backup', fb, 'gate',
         'Copies the database off this PC every 15 minutes.'),
        ('work', 'Record the first real work item or report', work > 0, '', 'Done automatically when your team saves one.'),
    ]
    return flags, [{'k': k, 'label': l, 'done': bool(d), 'go': g, 'hint': h} for k, l, d, g, h in steps]


def onboarding_get(s, w):
    if w['role'] != 'owner':
        return s.out({'e': 'denied'}, code=403)
    c = G['db']()
    try:
        G['dept_init'](c)
        flags, st = _steps(c)
        c2 = c.execute("select v from s where k='setup_done'").fetchone()
    finally:
        c.close()
    done = sum(1 for x in st if x['done'])
    return s.out({'steps': st, 'done': done, 'total': len(st), 'percent': round(100 * done / len(st)),
                  'dismissed': bool(flags.get('dismissed')), 'wizard_done': bool(flags.get('wizard_done')),
                  'since': c2[0] if c2 else ''})


def onboarding_post(s, w, b):
    if w['role'] != 'owner':
        return s.out({'e': 'denied'}, code=403)
    try:
        j = json.loads(b or b'{}')
    except Exception:
        return s.out({'e': 'Invalid JSON'}, code=400)
    k = j.get('k')
    if k not in ('depts', 'wizard_done', 'dismissed'):
        return s.out({'e': 'Unknown step'}, code=400)
    c = G['db']()
    try:
        flags = json.loads(G['gs'](c, 'onb') or '{}')
        flags[k] = bool(j.get('v', True))
        G['ss'](c, 'onb', json.dumps(flags))
    finally:
        c.close()
    bump()
    return s.out({'ok': 1})
