"""Ejecutar: python run.py

Sin dependencias externas para resolver, medir, validar y generar SVG.
Cada réplica corre en un proceso nuevo para aislar el pico de memoria RSS.
"""
import argparse
import csv
import json
import math
import os
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path
from common.model import Instance, evaluate, solution, PRECISION
from common.pareto import Archive, normalize, hv2, hv3, diversity

ROOT=Path(__file__).resolve().parent
ALGORITHMS=('exact_bb','geo_heuristic','metaheuristic')


def cpu_model():
    if os.name=='nt':
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'HARDWARE\DESCRIPTION\System\CentralProcessor\0') as key:
                return winreg.QueryValueEx(key,'ProcessorNameString')[0].strip()
        except OSError:
            pass
    return platform.processor() or platform.machine()


def peak_rss_mib():
    if os.name=='nt':
        import ctypes
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(s,ctypes.c_size_t) for s in ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
        obj=Counters();obj.cb=ctypes.sizeof(obj)
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        psapi=ctypes.WinDLL('psapi',use_last_error=True)
        kernel.GetCurrentProcess.restype=wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(Counters),wintypes.DWORD]
        if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(),ctypes.byref(obj),obj.cb):
            raise ctypes.WinError(ctypes.get_last_error())
        return obj.PeakWorkingSetSize/1024**2
    import resource
    raw=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return raw/(1024**2 if sys.platform=='darwin' else 1024)


def worker(args):
    # Importaciones y arranque de proceso fuera del cronómetro; el grafo, las
    # semillas geométricas y el optimizador sí están incluidos.
    module=__import__(args.algorithm,fromlist=['solve'])
    t=time.perf_counter()
    inst=Instance.load(args.instance[0])
    archive,info=module.solve(inst,seed=args.seed,seconds=args.bb_seconds,iterations=args.iterations,attempts=args.attempts)
    elapsed=time.perf_counter()-t
    memory=peak_rss_mib()
    sols=[solution(inst,route) for f,route in archive.items]
    result={'instance':inst.name,'N':inst.n,'algorithm':args.algorithm,'seed':args.seed,
            'time_s':elapsed,'peak_rss_mib':memory,'info':info,'solutions':sols,
            'feasible_output':bool(sols),'visibility_blocked_arcs':inst.blocked,
            'available_arcs':sum(e is not None for row in inst.edges for e in row)}
    print(json.dumps(result,ensure_ascii=False))


def summarize(runs):
    result=[]
    norms={}
    for n in sorted(set(r['N'] for r in runs)):
        group=[r for r in runs if r['N']==n]
        points=[s['objectives'] for r in group for s in r['solutions']]
        if not points:
            raise RuntimeError('No hay salidas factibles para normalizar.')
        lo=[min(p[k] for p in points) for k in range(3)]
        hi=[max(p[k] for p in points) for k in range(3)]
        norms[str(n)]={'lo':lo,'hi':hi,'reference_normalized':[1.1]*3,
                       'definition':'min/max compartidos de todas las salidas y replicas de esta instancia; no es una frontera optima conocida'}
        reference_archive=Archive()
        for r in group:
            for s in r['solutions']:
                reference_archive.add(s['objectives'],s['route'])
        union_points=normalize([f for f,_ in reference_archive.items],lo,hi)
        union_hv=hv3(union_points)
        for r in group:
            ps=normalize([s['objectives'] for s in r['solutions']],lo,hi)
            r.update({'hv3':hv3(ps),'hv2':hv2(ps),'diversity':diversity(ps),'front_size':len(ps),
                      'hv_ratio_to_observed_union':hv3(ps)/union_hv if union_hv else None})
        for alg in ALGORITHMS:
            rows=[r for r in group if r['algorithm']==alg]
            record={'N':n,'algorithm':alg,'replicas':len(rows),'complete':sum(r['info']['status']=='complete' for r in rows),
                    'feasible_replicas':sum(r['feasible_output'] for r in rows)}
            for field in ('time_s','peak_rss_mib','hv3','hv2','diversity','front_size','hv_ratio_to_observed_union'):
                vals=[r[field] for r in rows if r[field] is not None]
                record[field+'_mean']=statistics.mean(vals) if vals else None
                record[field+'_sd']=statistics.stdev(vals) if len(vals)>1 else (0 if vals else None)
            record['peak_rss_mib_max']=max(r['peak_rss_mib'] for r in rows)
            result.append(record)
    return result,norms


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--instance',nargs='+',help='Uno o más JSON; por defecto, las cuatro instancias exigidas.')
    parser.add_argument('--replicas',type=int,default=5)
    parser.add_argument('--bb-seconds',type=float,default=5.0,help='0: agotar árbol sin límite; puede ser inabordable.')
    parser.add_argument('--iterations',type=int,default=24000)
    parser.add_argument('--attempts',type=int,default=160)
    parser.add_argument('--output',default='results')
    parser.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    parser.add_argument('--algorithm',choices=ALGORITHMS)
    parser.add_argument('--seed',type=int,default=101,help=argparse.SUPPRESS)
    args=parser.parse_args()
    if args.replicas<1 or args.bb_seconds<0 or args.iterations<8 or args.attempts<8:
        parser.error('Réplicas >= 1, límite >= 0, iteraciones e intentos >= 8.')
    if args.worker:
        worker(args)
        return
    if not args.instance:
        from generate_instances import generate
        paths=list((ROOT/'instances').glob('N*.json'))
        if len(paths)!=4:
            paths=generate(ROOT/'instances')
        args.instance=[str(p) for p in sorted(paths)]
    out=Path(args.output).resolve()
    out.mkdir(parents=True,exist_ok=True)
    runs=[]
    for path in args.instance:
        path=str(Path(path).resolve())
        for alg in ALGORITHMS:
            for replica in range(args.replicas):
                seed=101+replica
                cmd=[sys.executable,str(ROOT/'run.py'),'--worker','--instance',path,'--algorithm',alg,'--seed',str(seed),'--bb-seconds',str(args.bb_seconds),'--iterations',str(args.iterations),'--attempts',str(args.attempts)]
                proc=subprocess.run(cmd,capture_output=True,text=True,encoding='utf-8',env={**os.environ,'PYTHONIOENCODING':'utf-8'},check=True)
                r=json.loads(proc.stdout)
                runs.append(r)
                print(f'N={r["N"]:2d} {alg:15s} semilla={seed} t={r["time_s"]:.3f}s RSS={r["peak_rss_mib"]:.1f}MiB |F|={len(r["solutions"])} {r["info"]["status"]}',flush=True)
                (out/'runs_checkpoint.json').write_text(json.dumps(runs,ensure_ascii=False,indent=2),encoding='utf-8')
    summary,norms=summarize(runs)
    env={'python':sys.version,'platform':platform.platform(),'machine':platform.machine(),'processor':platform.processor(),'cpu_model':cpu_model(),'logical_cpus':os.cpu_count(),
         'command':sys.argv,'clock':'perf_counter; incluye carga JSON, grafo y optimizador; excluye importaciones, proceso e informes',
         'memory':'RSS pico de proceso nuevo: PeakWorkingSetSize en Windows, ru_maxrss en Unix; incluye interprete',
         'parameters':vars(args),'generated_at_utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
    for name,obj in [('runs.json',runs),('summary.json',summary),('normalization.json',norms),('environment.json',env)]:
        (out/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
    with (out/'summary.csv').open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=list(summary[0]));writer.writeheader();writer.writerows(summary)
    with (out/'fronts.csv').open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.writer(f);writer.writerow(['N','algorithm','seed','distance','risk','recharges','route','recharge_at'])
        for r in runs:
            for s in r['solutions']:
                writer.writerow([r['N'],r['algorithm'],r['seed'],*s['objectives'],json.dumps(s['route']),json.dumps(s['recharge_at'])])
    from common.plots import line_chart,pareto_svg,route_svg
    figures=out/'figures';figures.mkdir(exist_ok=True)
    line_chart(figures/'time.svg',summary,'time_s_mean','Tiempo medio de cinco réplicas','Tiempo (s), escala logarítmica',log=True)
    line_chart(figures/'hypervolume.svg',summary,'hv3_mean','Hipervolumen tridimensional','HV3 normalizado, mayor es mejor')
    line_chart(figures/'diversity.svg',summary,'diversity_mean','Distancia media entre soluciones','Media de distancias euclídeas normalizadas')
    for n in sorted(set(r['N'] for r in runs)):
        pareto_svg(figures/f'pareto_N{n}.svg',runs,n)
        trial=next(r for r in runs if r['N']==n and r['algorithm']=='metaheuristic' and r['seed']==101)
        if trial['solutions']:
            inst=next(Instance.load(p) for p in args.instance if Instance.load(p).n==n)
            scales=[inst.scales[0]/PRECISION,inst.scales[1]/PRECISION,inst.scales[2]]
            s=min(trial['solutions'],key=lambda x:sum(a/b for a,b in zip(x['objectives'],scales)))
            route_svg(figures/f'route_N{n}.svg',inst,s)
    from common.dashboard import build_dashboard
    dashboard=build_dashboard(out,args.instance)
    print(f'Resultados guardados en {out}')
    print(f'Panel visual: {dashboard}')


if __name__=='__main__':
    main()
