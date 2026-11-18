# Skyline QMS - emergency password reset (run on the QMS computer, with the QMS window closed)
import sqlite3,hashlib,os,sys,secrets,base64
B=os.path.dirname(sys.executable if getattr(sys,'frozen',False) else os.path.abspath(__file__))
p=B+'/data/qms.db'
if not os.path.isfile(p):input('data/qms.db not found. Put this file inside the QMS folder.');sys.exit()
n=input('New password (min 6 characters): ').strip()
if len(n)<6:input('Too short. Nothing changed.');sys.exit()
c=sqlite3.connect(p)
salt=secrets.token_bytes(16); rounds=310000; digest=hashlib.pbkdf2_hmac('sha256',n.encode(),salt,rounds); ph='pbkdf2$%d$%s$%s'%(rounds,base64.urlsafe_b64encode(salt).decode(),base64.urlsafe_b64encode(digest).decode())
c.execute("insert or replace into s values('pw',?)",(ph,))
c.execute("insert or replace into s values('totp','')");c.commit();c.close()
input('Done. Password changed and 2FA turned OFF (set it up again in Security). All records are safe. Press Enter.')
