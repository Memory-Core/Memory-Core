import subprocess
def show(host,batch,text):
    if host not in ("codex","antigravity") or not isinstance(batch,str): return False
    script = 'on run argv\nset answer to display dialog (item 1 of argv) with title "Unreset" buttons {"OK"} default button 1 giving up after 6\nreturn gave up of answer\nend run'
    try:
        r=subprocess.run(["/usr/bin/osascript","-e",script,"--",text],capture_output=True,timeout=8)
        return r.returncode==0 and r.stdout.strip()==b"false"
    except (OSError,subprocess.TimeoutExpired):
        return False
