import os,sys,time,subprocess as sp,json,fcntl,re,shutil
from pathlib import Path
lab=Path(__file__).resolve().parents[2]
folder=lab/"Assets/SB01_P02/.build"
guard=lab.parents[2]/"work/guard/render_guard.py"
blender=Path("/Applications/Blender.app/Contents/MacOS/Blender")
assert guard.exists() and blender.exists() and (lab/"Output/lab.lock").is_file()
def safe():
    lst=sp.check_output(["ps","-axo","ucomm=,args="],text=True)
    for l in lst.splitlines():
        a=l.split(None,1)
        if len(a)<2:continue
        n,cmd=a
        if n.lower() in ("blender","ffmpeg") or (n.lower().startswith("python") and any(s in cmd for s in ("render_multishot.py","render_guard.py","voxcpm","render_orchestrator_v6.py"))) or (n.lower() in ("bash","zsh","sh") and " -c " not in cmd and "penuh.sh" in cmd):return False
    if sp.check_output(["sysctl","-n","kern.memorystatus_vm_pressure_level"]).strip()!=b'1':return False
    x,u=re.search(r"used =\s*([0-9.]+)([GM])",sp.check_output(["sysctl","-n","vm.swapusage"],text=True)).groups()
    if float(x)/(1024 if u=="M" else 1)>6:return False
    if shutil.disk_usage(lab).free<30*1024**3:return False
    return not re.search(r"(?:Thermal_Level|Performance_Level)\s*=\s*[1-9]|CPU_Speed_Limit\s*=\s*[1-9]?\d\b",sp.check_output(["pmset","-g","therm"],text=True))
q=Path(__file__).resolve().parent
n=sys.argv[1]
assert n in ('01','02','03','04','05','06','07','08')
p=q/'frames'/n;p.mkdir(exist_ok=True,parents=True)
with (lab/'Output/lab.lock').open('a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 assert safe(),'busy or guard'
 cmd=[sys.executable,'-B',str(guard),'--rss-mib','3700','--timeout','220','--min-free-gib','30','--out-dir',str(p),'--log',str(q/'guard.jsonl'),'--','nice','-n','16',str(blender),'-b','-t','2','--factory-startup','--python-exit-code','1','--python',str(q/'visual.py'),'--',n]
 with (q/f'{n}.log').open('w') as f:code=sp.call(cmd,stdout=f,stderr=sp.STDOUT)
 print((q/f'{n}.log').read_text()[-1300:]);sys.exit(code)
