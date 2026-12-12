"""Cuatro escenarios sintéticos anidados y reproducibles; sin datos reales."""
import json
import math
import random
from pathlib import Path
from common.geometry import inside
from common.model import Instance, evaluate, solution
from geo_heuristic.solver import solve


def generate(directory):
    directory=Path(directory)
    directory.mkdir(parents=True,exist_ok=True)
    polygons=[[[25,28],[39,28],[39,40],[25,40]],
              [[63,21],[76,21],[76,38],[63,38]],
              [[48,66],[64,66],[64,80],[48,80]]]
    rng=random.Random(20261212)
    # Diez anclas periféricas evitan generar destinos aislados: los arcos
    # consecutivos del anillo rodean los tres obstáculos. El hub puede
    # entrar y salir por el corredor occidental. Pequeño jitter elimina
    # colinealidades accidentales entre destinos.
    points=[]
    for angle in (180,225,270,315,0,45,75,105,135,160):
        a=math.radians(angle)
        xy=[round(50+43*math.cos(a)+rng.uniform(-.6,.6),3),
            round(50+43*math.sin(a)+rng.uniform(-.6,.6),3)]
        points.append({'id':len(points)+1,'xy':xy,'charger':len(points)%4!=2})
    while len(points)<25:
        xy=[round(rng.uniform(7,93),3),round(rng.uniform(7,93),3)]
        if any(inside(xy,p) for p in polygons):
            continue
        if sum((a-b)**2 for a,b in zip(xy,[50,50]))<70:
            continue
        if sum((a-b)**2 for a,b in zip(xy,[50,50]))<32**2:
            continue
        if any(sum((a-b)**2 for a,b in zip(xy,p['xy']))<30 for p in points):
            continue
        points.append({'id':len(points)+1,'xy':xy,'charger':len(points)%4!=2})
    written=[]
    for n in (10,15,20,25):
        data={'schema_version':1,'name':f'urban_N{n:02d}',
              'units':{'xy':'100 m','distance':'100 m','risk':'indice sintetico','energy':'unidad discreta'},
              'hub':{'id':0,'xy':[50,50]},'destinations':points[:n],
              'no_fly':polygons,'sensitive':[{'center':[45,47],'radius':18,'weight':2.8},
                                          {'center':[80,66],'radius':14,'weight':2.0}],
              'battery_capacity':120,'wind':0.28,'scales':[1000,1000,30],
              'generation':{'seed':20261212,'nested':True,'note':'N cuenta destinos; el hub es un vertice adicional.'}}
        inst=Instance(data)
        archive,_=solve(inst,seed=101,attempts=160)
        if not archive.items:
            raise RuntimeError(f'No se encontró testigo factible para N={n}.')
        # Testigo para validar el dataset; los algoritmos NO lo leen al buscar.
        f,route=min(archive.items,key=lambda x:x[0][0])
        assert evaluate(inst,route) is not None
        data['feasibility_witness']=solution(inst,route)
        path=directory/f'N{n:02d}.json'
        path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
        written.append(path)
    return written


if __name__=='__main__':
    for p in generate(Path(__file__).parent/'instances'):
        print(p)
