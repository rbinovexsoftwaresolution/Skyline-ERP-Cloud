#!/usr/bin/env python3
"""Read-only deployment preflight for Skyline ERP. Does not modify application data."""
from pathlib import Path
import sqlite3, hashlib, base64, hmac, sys, json, os
BASE=Path(__file__).resolve().parent.parent/'QMS_Project'
DB=BASE/'data'/'qms.db'
issues=[]; notes=[]
def check(label, ok, detail):
    print(('PASS' if ok else 'FAIL')+' | '+label+' | '+detail)
    if not ok: issues.append(label)
def is_default(stored):
    if not stored: return True
    if stored.startswith('pbkdf2$'):
        try:
            _, rounds, salt, digest=stored.split('$',3)
            got=hashlib.pbkdf2_hmac('sha256',b'admin123',base64.urlsafe_b64decode(salt),int(rounds))
            return hmac.compare_digest(base64.urlsafe_b64encode(got).decode(),digest)
        except Exception: return True
    return hmac.compare_digest(stored,hashlib.sha256(b'admin123').hexdigest())
check('Python version',sys.version_info>=(3,9),sys.version.split()[0])
check('Web application exists',(BASE/'web'/'index.html').is_file(),'QMS_Project/web/index.html')
check('Production server exists',(BASE/'server_production.py').is_file(),'QMS_Project/server_production.py')
check('Data directory exists',DB.exists(),str(DB))
if DB.exists():
    try:
        c=sqlite3.connect(DB); row=c.execute("select v from s where k='pw'").fetchone(); c.execute('pragma integrity_check'); integrity=c.fetchone()[0]; c.close()
        check('Owner factory password changed',not is_default(row[0] if row else ''),'Factory password must not remain admin123')
        check('SQLite integrity',integrity=='ok',integrity)
    except Exception as e: check('SQLite readable',False,type(e).__name__+': '+str(e))
else: notes.append('First launch creates the database; rerun preflight after first login and password change.')
for d in ('data','backups'):
    p=BASE/d
    if p.exists():
        try:
            mode=p.stat().st_mode & 0o777
            if os.name!='nt': check(d+' permissions',mode & 0o077==0,oct(mode)+' (owner-only recommended)')
            else: notes.append('Verify Windows ACLs on '+str(p)+' manually.')
        except Exception: pass
print('\nRESULT:', 'BLOCKED - fix failures before deployment' if issues else 'PREFLIGHT PASSED (not a security certification)')
for n in notes: print('NOTE | '+n)
sys.exit(1 if issues else 0)
