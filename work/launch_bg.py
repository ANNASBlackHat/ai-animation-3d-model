import subprocess, sys, os
# usage: launch_bg.py <script.sh> <logfile>
script, log = sys.argv[1], sys.argv[2]
p = subprocess.Popen(["bash", script], stdout=open(log,"w"), stderr=subprocess.STDOUT, start_new_session=True, cwd="/content")
print("launched pid", p.pid, "log", log)
