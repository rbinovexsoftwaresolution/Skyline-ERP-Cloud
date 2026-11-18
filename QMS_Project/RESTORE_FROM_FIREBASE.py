"""Manual restore: python RESTORE_FROM_FIREBASE.py  -> data/qms.db.restored (+ data/_restored_files).
The server also restores by itself at start-up when data/qms.db is missing or damaged."""
import os,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import fb_sync
print(fb_sync.restore(os.path.dirname(os.path.abspath(__file__)))+"\nStop the server, keep the old qms.db safe, rename qms.db.restored to qms.db, start again.")
