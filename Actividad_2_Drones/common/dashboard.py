"""Informe visual autónomo generado desde las mediciones guardadas.

No ejecuta optimizadores, no necesita conexión ni bibliotecas externas.
El HTML incluye los datos para poder abrirlo con doble clic, también fuera
de la carpeta del proyecto. Las métricas originales no se modifican.
"""
import csv
import json
from pathlib import Path
from .model import Instance,PRECISION,solution
from .pareto import Archive,hv3,normalize

NAMES={'exact_bb':'Ramificación y poda','geo_heuristic':'Geométrico','metaheuristic':'Recocido simulado'}


def battery_profile(inst,sol):
    """Comprobación física de la ruta guardada, incluida la vuelta al hub."""
    seq=[0]+sol['route']+[0]
    recharge=set(sol['recharge_at'])
    if len(recharge)!=len(sol['recharge_at']) or 0 in recharge:
        raise ValueError('Plan de recarga no válido.')
    if not recharge.issubset(set(sol['route'])) or any(not inst.chargers[i] for i in recharge):
        raise ValueError('Recarga en un punto sin cargador.')
    level=inst.capacity
    result=[]
    for k,(a,b) in enumerate(zip(seq,seq[1:])):
        arrival=level
        if a in recharge:level=inst.capacity
        edge=inst.edges[a][b]
        if edge is None or level<edge[2]:
            raise ValueError('Vuelo no factible en el informe.')
        before=level;level-=edge[2]
        result.append({'from':a,'to':b,'arrival_before_charge':arrival,'departure':before,'arrival':level,'energy':edge[2],'charged':a in recharge})
    if len(recharge)!=sol['objectives'][2]:
        raise ValueError('Número de recargas inconsistente.')
    return result


def prepare_payload(results,instance_paths):
    results=Path(results)
    runs=json.loads((results/'runs.json').read_text(encoding='utf-8'))
    from .statistics_report import summarize, ALGORITHMS
    if not runs:
        raise ValueError('No hay mediciones.')
    for n in {r['N'] for r in runs}:
        group = [r for r in runs if r['N'] == n]
        keys = {(r['seed'], r['algorithm']) for r in group}
        if len(keys) != len(group) or keys != {(r['seed'], a) for r in group for a in ALGORITHMS}:
            raise ValueError('Faltan métodos o hay réplicas duplicadas.')
    summary, norms = summarize(runs)
    envpath=results/'environment.json'
    env=json.loads(envpath.read_text(encoding='utf-8')) if envpath.exists() else {}
    models={}
    for path in instance_paths:
        inst=Instance.load(path)
        if inst.n in models:raise ValueError('El panel requiere una instancia por tamaño N.')
        models[inst.n]=inst
    if not runs:raise ValueError('No hay ejecuciones para visualizar.')
    sizes=sorted({r['N'] for r in runs})
    if set(sizes)-models.keys():raise ValueError('Faltan instancias de los resultados seleccionados.')
    maps={}
    refs={}
    for n in sizes:
        inst=models[n]
        group=[r for r in runs if r['N']==n]
        if any(r['instance']!=inst.name for r in group):
            raise ValueError('El nombre de la instancia no coincide con los resultados.')
        for r in group:
            for sol in r['solutions']:
                truth=solution(inst,sol['route'])
                if any(abs(a-b)>1e-6 for a,b in zip(truth['objectives'],sol['objectives'])):
                    raise ValueError('Los objetivos de una ruta no coinciden con la instancia.')
                battery_profile(inst,sol)
        maps[str(n)]={'name':inst.name,'points':inst.points,'chargers':inst.chargers,
            'capacity':inst.capacity,'polygons':inst.polygons,'sensitive':inst.data.get('sensitive',[]),
            'edges':[[None if e is None else [e[0]/PRECISION*.1,e[1]/PRECISION,e[2]] for e in row] for row in inst.edges]}
        complete=[r for r in group if r['algorithm']=='exact_bb' and r['info']['status']=='complete']
        archive=Archive()
        base=complete[:1] if complete else group
        for r in base:
            for sol in r['solutions']:archive.add(sol['objectives'],sol['route'])
        bounds=norms[str(n)]
        volume=hv3(normalize([f for f,_ in archive.items],bounds['lo'],bounds['hi']))
        abc=[]
        if n==10 and complete:
            abc=[{'label':chr(65+i),'objectives':f} for i,(f,route) in enumerate(sorted(archive.items)[:26])]
        refs[str(n)]={'kind':'certified' if complete else 'observed','hv3':volume,'front_size':len(archive.items),'abc':abc}
    # Keep useful experimental metadata, without local user/workspace paths.
    environment={k:env.get(k) for k in ('python','platform','cpu_model','logical_cpus','generated_at_utc') if env.get(k) is not None}
    environment['parameters']={k:v for k,v in env.get('parameters',{}).items() if k in ('replicas','bb_seconds','iterations','attempts')}
    return {'version':1,'sizes':sizes,'summary':summary,'runs':runs,'maps':maps,'references':refs,'environment':environment,
            'run_count':len(runs),'recorded_routes':sum(len(r['solutions']) for r in runs)}


def write_readable_csv(path,summary):
    def number(x):return '' if x is None else f'{x:.6f}'.rstrip('0').rstrip('.').replace('.',',')
    with Path(path).open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow(['Destinos','Método','Tiempo medio (s)','DE tiempo (s)','Memoria pico máxima (MiB)','Hipervolumen medio','DE hipervolumen','Diversidad media','DE diversidad','Estado'])
        for r in summary:
            state='Heurístico'
            if r['algorithm']=='exact_bb':state='Certificado' if r['complete']==r['replicas'] else f'{r["complete"]}/{r["replicas"]} búsquedas completas'
            writer.writerow([r['N'],NAMES[r['algorithm']],*[number(r[k]) for k in ('time_s_mean','time_s_sd','peak_rss_mib_max','hv3_mean','hv3_sd','diversity_mean','diversity_sd')],state])


def render_html(payload):
    template=Path(__file__).with_name('dashboard_template.html').read_text(encoding='utf-8')
    data=json.dumps(payload,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<','\\u003c').replace('>','\\u003e').replace('&','\\u0026')
    if template.count('__PAYLOAD__')!=1:raise ValueError('Plantilla de panel no válida.')
    return template.replace('__PAYLOAD__',data)


def build_dashboard(results,instance_paths,output=None):
    results=Path(results)
    payload=prepare_payload(results,instance_paths)
    out=Path(output) if output else results/'panel_resultados.html'
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(render_html(payload),encoding='utf-8')
    write_readable_csv(results/'resumen_legible.csv',payload['summary'])
    return out
