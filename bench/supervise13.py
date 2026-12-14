"""R13 pressure-guarded Lemonade run on the fresh validation set."""
import fcntl,hashlib,json,os,signal,socket,subprocess as sp,sys,time
from pathlib import Path
from czengine.model import LocalBackend

STUDY=Path(__file__).resolve().parents[3]
ENGINE=Path(__file__).resolve().parents[1]

def sample():
    mem={l.split(':')[0]:int(l.split()[1]) for l in Path('/proc/meminfo').read_text().splitlines()}
    vm={l.split()[0]:int(l.split()[1]) for l in Path('/proc/vmstat').read_text().splitlines()}
    psi=float(Path('/proc/pressure/memory').read_text().split('avg10=')[1].split()[0])
    temps=[int(f.read_text())/1000 for f in Path('/sys/class/hwmon').glob('hwmon*/temp*_input')]
    return dict(ts=time.time(),free=mem['MemAvailable']/2**20,psi=psi,temp=max(temps),
                out=vm['pswpout']*os.sysconf('SC_PAGE_SIZE')/2**20,
                swap=mem['SwapTotal']-mem['SwapFree'])

def stop(a,original):
    return a['free']<6 or a['out']-original['out']>=16 or a['psi']>=1 or a['temp']>=94

def wait_start(original,seconds=45):
    deadline=time.monotonic()+seconds
    while True:
        a=sample()
        if a['free']>23 and a['out']==original['out'] and a['psi']==0 and a['temp']<70:
            return a
        if time.monotonic()>=deadline:raise RuntimeError({'start_gate_timeout':a})
        print('waiting for safe start',json.dumps(a),flush=True)
        time.sleep(5)

def worker(folder,model):
    b=LocalBackend('lemonade','CZ-LFM',18305,timeout=65)
    tool=next((Path.home()/'.local/share/cz-research-1213/lemon').glob('*/lemonade'))
    def cli(*args):sp.run([tool,'--port','18305',*args],check=True,timeout=90)
    cli('telemetry','off')
    assert b.request('/api/v1/health')['telemetry']['enabled'] is False
    template=str((ENGINE/'short3.jinja').absolute())
    cli('load','CZ-LFM','--llamacpp','cpu','--ctx-size','4096',
        f'--llamacpp-args=--no-repack --threads 8 --parallel 1 --reasoning off --chat-template-file {template} --no-cache-prompt --cache-ram 0')
    meta=b.request('/api/v1/health')['all_models_loaded'][0]
    assert model in meta['launch_command'] and meta['backend_alive']
    (folder/'meta.json').write_text(json.dumps(meta))
    assert b.health()
    print('checkpoint and backend verified',flush=True)
    rev=sp.check_output(['git','-C',str(ENGINE),'rev-parse','HEAD'],text=True).strip()
    from bench.study13 import measure
    measure(folder,b,0,rev)

def run(root):
    lock=Path.home()/'.cache/cz-admission/run.lock';lock.parent.mkdir(exist_ok=True,parents=True)
    fd=lock.open('a');fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
    root.mkdir(mode=0o700)
    model=json.loads((STUDY/'settings.ssd').read_text().splitlines()[1].split('=',1)[1])[0]
    assert Path(model).stat().st_size==14526259424
    with open(model,'rb') as f:
        assert hashlib.file_digest(f,'sha256').hexdigest()=='ed9be86be844d32bee1d810278b4f25bd27c36a2f8b096cbddb27c95b03a6b75'
    original=sample();time.sleep(3)
    dest=(root/'0-lemonade').absolute();dest.mkdir();print(dest,flush=True)
    for port in (18081,18305,8001,13305,11434):
        with socket.socket() as s:assert s.connect_ex(('127.0.0.1',port))!=0
    unit=f'cz-r13-{os.getpid()}-0'
    home=Path.home()/'.local/share/cz-research-1213'
    for d in ('cache','config'):
        sp.run(['cp','-a',str(home/d),str(dest/d)],check=True)
    common=['systemd-run','--user','--unit='+unit,'--collect','-p','MemoryMax=8G','-p','MemorySwapMax=0',
            '-p','RuntimeMaxSec=420','-p','IOAccounting=yes','-p','UMask=0077']
    cmd=['--setenv=HF_HOME='+str(home/'hf'),'--setenv=HF_HUB_OFFLINE=1',
         next((home/'lemon').glob('*/lemond')),'--host','127.0.0.1','--port','18305','--no-broadcast',
         '--log-file',dest/'server.log',dest/'cache',dest/'config']
    wait_start(original)
    assert __import__('shutil').disk_usage('.').free>5*2**30
    start=time.monotonic();proc=None
    sp.run(common+cmd,check=True)
    try:
        with (dest/'host.jsonl').open('x') as f:
            while True:
                a=sample();print(json.dumps(a),file=f,flush=True)
                if stop(a,original):raise RuntimeError(a)
                if time.monotonic()-start>400:raise TimeoutError()
                if proc is None:
                    sp.run(['systemctl','--user','is-active','--quiet',unit],check=True)
                    if not sp.call(['curl','--noproxy','*','--max-time','0.3','-fs','http://127.0.0.1:18305/api/v1/health'],stdout=sp.DEVNULL):
                        proc=sp.Popen([sys.executable,__file__,'worker',str(dest),model],start_new_session=True)
                elif proc.poll() is not None:
                    if proc.returncode:raise RuntimeError('worker failure')
                    break
                time.sleep(.1)
    finally:
        if proc and proc.poll() is None:os.killpg(proc.pid,signal.SIGTERM)
        with (dest/'unit.txt').open('x') as f:
            sp.run(['systemctl','--user','show',unit,'-p','MemoryPeak','-p','MemorySwapCurrent','-p','CPUUsageNSec','-p','IOReadBytes','-p','MemoryMax'],stdout=f)
        sp.run(['systemctl','--user','stop',unit]);time.sleep(10)
    for port in (18305,18081,8001):
        with socket.socket() as s:assert s.connect_ex(('127.0.0.1',port))!=0

if __name__=='__main__':
    if sys.argv[1]=='worker':worker(Path(sys.argv[2]),sys.argv[3])
    else:run(Path(sys.argv[1]))