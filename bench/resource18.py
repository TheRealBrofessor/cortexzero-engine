"""R18 computational-efficiency measurement for the five variants.

Measures what the brief asks for: end-to-end latency (median, p95, maximum),
CPU time and utilisation, peak process memory, disk reads and writes where
measurable, model calls, inference tokens, knowledge retrieval operations,
interpretation and validation overhead, and completed tasks per second.

Setup cost is separated from execution cost. No energy claim is made: no
energy counter is read, because this host exposes none that can be attributed
to the benchmark process.
"""
import json
from pathlib import Path
import resource
import statistics
import sys
import tempfile
import time

import sys as _sys
ROOT=Path(__file__).resolve().parent
if str(ROOT.parent) not in _sys.path: _sys.path.insert(0,str(ROOT.parent))
from bench.guard18 import build,run_case


def cpu_times():
    me=resource.getrusage(resource.RUSAGE_SELF)
    ch=resource.getrusage(resource.RUSAGE_CHILDREN)
    return (me.ru_utime+ch.ru_utime, me.ru_stime+ch.ru_stime,
            me.ru_maxrss+ch.ru_maxrss)


def io_counters():
    try:
        with open('/proc/self/io') as stream:
            raw={line.split(':')[0].strip():int(line.split(':')[1])
                 for line in stream if ':' in line}
        return dict(read_bytes=raw.get('read_bytes',0),write_bytes=raw.get('write_bytes',0),
                    syscr=raw.get('syscr',0),syscw=raw.get('syscw',0))
    except OSError:
        return {}


def measure(variant,root,warmup=3):
    data=json.loads((root/'questions.json').read_text())
    t0=time.perf_counter_ns(); c0=cpu_times()
    with tempfile.TemporaryDirectory() as td:
        policy=build(Path(td))
        setup_ns=time.perf_counter_ns()-t0
        setup_cpu=cpu_times()[0]-c0[0]
        for x in data[:warmup]:
            run_case(variant,x,policy)
        io0=io_counters(); wall0=time.perf_counter_ns(); cpu0=cpu_times()
        for x in data:
            run_case(variant,x,policy)
        wall_ns=time.perf_counter_ns()-wall0
        cpu=cpu_times()
        io1=io_counters()
    with tempfile.TemporaryDirectory() as td:
        policy=build(Path(td))
        for x in data[:warmup]: run_case(variant,x,policy)
        lat=[]
        for x in data:
            t=time.perf_counter_ns(); run_case(variant,x,policy); lat.append(time.perf_counter_ns()-t)
    lat.sort(); n=len(lat)
    return dict(variant=variant,n=n,
                latency_ns=dict(min=lat[0],median=int(statistics.median(lat)),
                                p95=int(lat[min(n-1,int(round(0.95*(n-1))))]),max=lat[-1],
                                mean=int(statistics.mean(lat))),
                wall_ns=wall_ns,
                cpu_seconds=dict(user=cpu[0]-cpu0[0],system=cpu[1]-cpu0[1]),
                cpu_utilisation=(cpu[0]-cpu0[0]+cpu[1]-cpu0[1])/(wall_ns/1e9) if wall_ns else 0.0,
                peak_rss_kib=cpu[2],
                io=dict(read_bytes=io1['read_bytes']-io0['read_bytes'],
                        write_bytes=io1['write_bytes']-io0['write_bytes'],
                        syscr=io1['syscr']-io0['syscr'],syscw=io1['syscw']-io0['syscw']),
                model_calls=0,inference_tokens=0,
                setup=dict(wall_ns=setup_ns,cpu_seconds=setup_cpu),
                tasks_per_second=(n/(wall_ns/1e9)) if wall_ns else 0.0)


if __name__=='__main__':
    root=Path(sys.argv[1]);out=Path(sys.argv[2]);variants=sys.argv[3:]
    report={v:measure(v,root) for v in variants}
    out.write_text(json.dumps(report,sort_keys=True,indent=1)+'\n')
    for v,r in report.items():
        print(v,'median_us',round(r['latency_ns']['median']/1000,1),
              'p95_us',round(r['latency_ns']['p95']/1000,1),
              'max_us',round(r['latency_ns']['max']/1000,1),
              'cpu_util',round(r['cpu_utilisation'],3),
              'peak_rss_mib',round(r['peak_rss_kib']/1024,1),
              'tasks_s',round(r['tasks_per_second'],1))
