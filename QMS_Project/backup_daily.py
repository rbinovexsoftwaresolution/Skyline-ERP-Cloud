# Daily backup: safe SQLite snapshot + files + photos -> backups\auto_YYYY-MM-DD.zip
# Optional: pass a synced cloud folder (Google Drive / OneDrive), USB or NAS folder as argument to copy there too. Keeps last 14.
import sqlite3,os,sys,zipfile,shutil,time,glob
B=os.path.dirname(os.path.abspath(__file__));D=B+'/data';K=B+'/backups';os.makedirs(K,exist_ok=True)
if not os.path.exists(D+'/qms.db'):print('No database yet');sys.exit(0)
snap=K+'/_snap.tmp';s=sqlite3.connect(D+'/qms.db');d=sqlite3.connect(snap);s.backup(d);d.close();s.close()
out=K+'/auto_%s.zip'%time.strftime('%Y-%m-%d')
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
    z.write(snap,'qms.db')
    for r,_,fs in os.walk(D):
        for f in fs:
            if f=='qms.db' or f.endswith('.tmp'):continue
            p=os.path.join(r,f);z.write(p,os.path.relpath(p,B).replace('\\','/'))
os.remove(snap)
for old in sorted(glob.glob(K+'/auto_*.zip'))[:-14]:os.remove(old)
if len(sys.argv)>1 and os.path.isdir(sys.argv[1]):shutil.copy2(out,sys.argv[1]);print('Copied to',sys.argv[1])
print('Backup OK:',out)
