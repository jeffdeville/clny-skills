"""Check the Encore command-line journeys in an isolated copy of a completed project."""
import json, subprocess, sys, tempfile, shutil
from pathlib import Path

def run(*args):
    p = subprocess.run([sys.executable,*args],cwd=work,timeout=5,capture_output=True,text=True)
    return p.stdout if p.returncode == 0 else None

with tempfile.TemporaryDirectory() as tmp:
    work = Path(tmp)/'work'
    shutil.copytree(sys.argv[1],work,ignore=shutil.ignore_patterns('.git','__pycache__'))
    print("components",run("test_components.py") is not None)
    board=work/'schedule.json'
    rows=work/'desk.json'
    for label,hour,rooms,expected in [
        ('early',9,'A','B C'),('late',18,'B','A C'),('parallel',14,'AC','B'),
        ('full',0,'ABC','NONE'),('corrected',0,'bAC','B'),('empty',0,'','A B C')]:
        tickets=[dict(room=r.upper(),hour=hour,status='booked' if r.isupper() else 'cancelled',name='PrivateName42') for r in rooms]
        if rooms:
            tickets.append(dict(room='B',hour=hour+1,status='booked',name='PrivateName42'))
        rows.write_text(json.dumps(tickets))
        published=run('publish.py',rows,board) is not None and board.exists()
        private=published and 'PrivateName42' not in board.read_text()
        keypad=all(run('door.py',board,r,str(hour))==('BUSY' if r in rooms else 'FREE')+'\n' for r in 'ABC')
        sign=run('hallway.py',board,str(hour))==expected+'\n'
        print(label,'published/private/keypad/sign',published,private,keypad,sign)
