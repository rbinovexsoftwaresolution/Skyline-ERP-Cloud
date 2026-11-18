# Re-opens the owner sign-up (forgot password / fresh start). Records are NOT touched.
# Run on the server PC with the Skyline window closed. A NEW one-time setup key is created.
import sqlite3,os,sys,secrets
B=os.path.dirname(sys.executable if getattr(sys,'frozen',False) else os.path.abspath(__file__))
p=B+'/data/qms.db'
if not os.path.isfile(p):input('data/qms.db not found. Nothing to reset. Press Enter.');sys.exit()
if input('This removes the owner password + 2-step sign-in and re-opens sign-up. Type YES to continue: ').strip()!='YES':sys.exit('Cancelled.')
c=sqlite3.connect(p);c.execute("delete from s where k in ('pw','totp','owner_email','setup_done')");c.commit();c.close()
al='ABCDEFGHJKLMNPQRSTUVWXYZ23456789';k='SKY-'+'-'.join(''.join(secrets.choice(al) for _ in range(4)) for _ in range(3))
open(B+'/setup_key.txt','w').write(k+'\n')
input('Done. New setup key: %s\nStart the server and open the browser: the sign-up page appears. Press Enter.'%k)
