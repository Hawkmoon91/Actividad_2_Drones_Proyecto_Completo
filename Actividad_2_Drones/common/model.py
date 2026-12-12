"""Grafo dirigido de visibilidad y planificación óptima de recargas.

Los únicos vértices son hub y destinos. Algunos destinos tienen cargador.
Un arco es un vuelo rectilíneo visible; no se introducen atajos a través de
otros destinos ni estaciones repetidas. La elección es una instancia válida
del problema, no un modelo universal de logística urbana.
"""
import json
import math
from pathlib import Path
from .geometry import EPS, inside, intersects, circle_length, visible

PRECISION = 1_000_000  # distancia y riesgo enteros, para dominancia sin ruido FP


class Instance:
    def __init__(self, data):
        self.data = data
        self.name = data.get('name', 'instancia')
        self.points = [tuple(data['hub']['xy'])] + [tuple(x['xy']) for x in data['destinations']]
        self.n = len(self.points)-1
        if self.n < 2 or self.n > 60:
            raise ValueError('Se requieren de 2 a 60 destinos.')
        if any(len(p)!=2 or not all(isinstance(v,(int,float)) and math.isfinite(v) and abs(v)<=1e5 for v in p) for p in self.points):
            raise ValueError('Coordenadas 2D finitas en [-100000,100000].')
        if len(set(self.points)) != len(self.points):
            raise ValueError('Los vértices deben tener posiciones distintas.')
        self.polygons = [[tuple(x) for x in p] for p in data['no_fly']]
        for p in self.polygons:
            if len(p)<3 or len(set(p))!=len(p):
                raise ValueError('Polígono degenerado.')
            if any(len(x)!=2 or not all(isinstance(v,(int,float)) and math.isfinite(v) and abs(v)<=1e5 for v in x) for x in p):
                raise ValueError('Coordenadas de polígono no válidas.')
            area=sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(p,p[1:]+p[:1]))
            if abs(area)<EPS:
                raise ValueError('Polígono de área cero.')
            for i in range(len(p)):
                for j in range(i+1,len(p)):
                    if j==i+1 or (i==0 and j==len(p)-1):
                        continue
                    if intersects(p[i],p[(i+1)%len(p)],p[j],p[(j+1)%len(p)]):
                        raise ValueError('Se requieren polígonos simples.')
        if any(inside(x,p) for x in self.points for p in self.polygons):
            raise ValueError('Vértice dentro de una zona no-fly o sobre su borde.')
        self.capacity = data['battery_capacity']
        if type(self.capacity) is not int or self.capacity<=0:
            raise ValueError('battery_capacity debe ser entero positivo.')
        self.chargers = [True]+[bool(x.get('charger',False)) for x in data['destinations']]
        self.scales = list(data.get('scales', [1000.0,1000.0,30.0]))
        if len(self.scales)!=3 or any(not math.isfinite(x) or x<=0 for x in self.scales):
            raise ValueError('Tres escalas estrictamente positivas.')
        self.scales[:2]=[x*PRECISION for x in self.scales[:2]]
        wind = data.get('wind',0.28)
        if not math.isfinite(wind) or abs(wind)>=1:
            raise ValueError('wind debe tener módulo menor que uno.')
        sensitive=data.get('sensitive',[])
        for z in sensitive:
            if len(z['center'])!=2 or not all(math.isfinite(x) for x in z['center']) or not math.isfinite(z['radius']) or z['radius']<=0 or not math.isfinite(z['weight']) or z['weight']<0:
                raise ValueError('Disco sensible no válido.')
        m=self.n+1
        self.edges=[[None]*m for _ in range(m)]
        self.blocked=0
        for i,a in enumerate(self.points):
            for j,b in enumerate(self.points):
                if i==j:
                    continue
                if not visible(a,b,self.polygons):
                    self.blocked+=1
                    continue
                d=math.dist(a,b)
                risk=0.02*d+sum(z['weight']*circle_length(a,b,z['center'],z['radius']) for z in sensitive)
                energy=max(1,math.ceil(d*(1+wind*(b[0]-a[0])/d)))
                if energy<=self.capacity:
                    self.edges[i][j]=(int(round(d*PRECISION)),int(round(risk*PRECISION)),energy)

    @classmethod
    def load(cls,path):
        return cls(json.loads(Path(path).read_text(encoding='utf-8')))


def recharge_plan(inst, route, detail=False):
    """Mínimo número de recargas para un orden fijo, O(N).

    Alcanzar el punto de recarga más lejano dentro de la autonomía domina
    cualquier parada anterior: deja una batería llena más adelante. El
    argumento de intercambio se aplica porque los consumos son positivos y
    no dependen de la carga. No cuenta la carga inicial ni la llegada al hub.
    """
    seq=(0,)+tuple(route)+(0,)
    prefix=[0]
    for a,b in zip(seq,seq[1:]):
        e=inst.edges[a][b]
        if e is None:
            return None
        prefix.append(prefix[-1]+e[2])
    last=0
    far=0
    stops=[]
    for k in range(1,len(seq)):
        if prefix[k]-prefix[last]>inst.capacity:
            if far==last:
                return None
            last=far
            stops.append(seq[last])
            if prefix[k]-prefix[last]>inst.capacity:
                return None
        if k<len(seq)-1 and inst.chargers[seq[k]]:
            far=k
    return stops if detail else len(stops)


def evaluate(inst,route):
    """Evalúa una permutación; devuelve None si no es factible."""
    if len(route)!=inst.n or set(route)!=set(range(1,inst.n+1)):
        return None
    seq=(0,)+tuple(route)+(0,)
    d=r=0
    for a,b in zip(seq,seq[1:]):
        edge=inst.edges[a][b]
        if edge is None:
            return None
        d+=edge[0]
        r+=edge[1]
    count=recharge_plan(inst,route)
    return None if count is None else (d,r,count)


def solution(inst,route):
    f=evaluate(inst,route)
    if f is None:
        raise ValueError('Ruta no factible.')
    return {'route':list(route),'objectives':[f[0]/PRECISION,f[1]/PRECISION,f[2]],'recharge_at':recharge_plan(inst,route,True)}
