"""Skyline ERP - free online launcher.
Runs the server (auto-restart if it stops) and a free Cloudflare quick tunnel (auto-restart).
Every time a new https link appears it is: saved in CURRENT_LINK.txt, pushed to Firebase (so your fixed
Firebase address redirects to it), and emailed to the owner."""
import subprocess,sys,os,re,time,threading,json,sqlite3,smtplib,ssl
from email.message import EmailMessage
H=os.path.dirname(os.path.abspath(__file__));Q=os.path.join(H,'QMS_Project');sys.path.insert(0,Q)
def server_loop():
    while True:
        subprocess.call([sys.executable,'server_production.py','--proxy','--nobrowser'],cwd=Q);print('Server stopped - restarting in 5 s');time.sleep(5)
def mail_owner(url):
    c=sqlite3.connect(os.path.join(Q,'data','qms.db'));g=lambda k:(c.execute('select v from s where k=?',(k,)).fetchone() or [''])[0]
    m=json.loads(g('mail') or '{}');to=g('owner_email') or m.get('to');c.close()
    if not m.get('host') or not to:return False
    e=EmailMessage();e['Subject']='Skyline ERP online link';e['From']=m.get('from') or m.get('user');e['To']=to;e.set_content('Today\'s Skyline ERP link:\n'+url+'\n')
    port=int(m.get('port') or 587)
    if port==465:v=smtplib.SMTP_SSL(m['host'],port,context=ssl.create_default_context(),timeout=20)
    else:
        v=smtplib.SMTP(m['host'],port,timeout=20)
        if port!=25:v.starttls(context=ssl.create_default_context())
    if m.get('user'):v.login(m['user'],m.get('pw',''))
    v.send_message(e);v.quit();return True
def announce(url):
    open(os.path.join(H,'CURRENT_LINK.txt'),'w').write(url+'\n');print('\n  ONLINE LINK:',url,'\n')
    try:
        import fb_sync;cf=fb_sync.cfg(Q)
        if cf:fb_sync.put_link(cf,fb_sync.login(cf),url);print('  Firebase fixed address updated')
    except Exception as ex:print('  Firebase link update failed:',type(ex).__name__)
    try:print('  Link emailed to owner' if mail_owner(url) else '  Link email skipped (email settings not saved yet)')
    except Exception as ex:print('  Link email skipped:',type(ex).__name__)
def tunnel_loop():
    exe=os.environ.get('SKY_CLOUDFLARED') or os.path.join(H,'cloudflared.exe')
    if not os.path.exists(exe):print('\ncloudflared.exe not found next to this file. Download it from Cloudflare, rename to cloudflared.exe, run again.');return
    while True:
        p=subprocess.Popen([exe,'tunnel','--url','http://127.0.0.1:8765','--no-autoupdate'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);seen=False
        for line in p.stdout:
            m=re.search(r'https://[a-z0-9-]+\.trycloudflare\.com',line)
            if m and not seen:seen=True;threading.Thread(target=announce,args=(m.group(0),),daemon=True).start()
        print('Tunnel stopped - restarting in 5 s');time.sleep(5)
if __name__=='__main__':
    threading.Thread(target=server_loop,daemon=True).start();time.sleep(4);tunnel_loop()
    while True:time.sleep(3600)
