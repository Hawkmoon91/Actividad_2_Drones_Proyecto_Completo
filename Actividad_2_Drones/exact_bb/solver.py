"""Branch-and-bound multiobjetivo exacto al agotar el árbol.

Un límite de tiempo produce SOLO una aproximación y status=time_limit.
Se conserva un representante por vector objetivo, no todos los tours empatados.
Las cotas ignoran conectividad y autonomía: son relajaciones admisibles.
"""
import math
import time
from functools import lru_cache
from common.pareto import covers
from common.model import evaluate
from geo_heuristic.solver import solve as geometric


def battery_labels(inst,labels,edge,arrival):
    """Cada etiqueta es (recargas, energía restante), con dominancia de recurso."""
    candidates=[]
    for c,b in labels:
        if b>=edge[2]:
            candidates.append((c,b-edge[2]))
            if arrival and inst.chargers[arrival]:
                candidates.append((c+1,inst.capacity))
    # Orden ascendente de recargas y descendente de batería. La mejor batería
    # para el mismo o menor número de paradas domina cualquier otra etiqueta.
    kept=[]
    best=-1
    for c,b in sorted(set(candidates),key=lambda x:(x[0],-x[1])):
        if b>best:
            kept.append((c,b))
            best=b
    return kept


def make_bounds(inst):
    @lru_cache(maxsize=60000)
    def bound(last,mask):
        unvisited=[i for i in range(1,inst.n+1) if mask>>(i-1)&1]
        sources=[last]+unvisited
        targets=unvisited+[0]
        out=[0,0,0]
        incoming=[0,0,0]
        for source in sources:
            choices=[inst.edges[source][j] for j in targets if j!=source and inst.edges[source][j] is not None]
            if not choices:
                return (math.inf,)*3
            for k in range(3):
                out[k]+=min(x[k] for x in choices)
        for target in targets:
            choices=[inst.edges[i][target] for i in sources if i!=target and inst.edges[i][target] is not None]
            if not choices:
                return (math.inf,)*3
            for k in range(3):
                incoming[k]+=min(x[k] for x in choices)
        return tuple(max(a,b) for a,b in zip(out,incoming))
    return bound


def solve(inst,seed=0,seconds=5.0,attempts=160,**kwargs):
    started=time.perf_counter()
    archive,_=geometric(inst,seed,attempts)
    bound=make_bounds(inst)
    nodes=pruned=leaves=0
    stopped=False
    route=[]
    full=(1<<inst.n)-1
    # El orden de expansión favorece distancia y riesgo, sin eliminar ramas.
    order=[sorted(range(1,inst.n+1),key=lambda j:(inst.edges[i][j][0]/inst.scales[0]+inst.edges[i][j][1]/inst.scales[1]) if inst.edges[i][j] else math.inf) for i in range(inst.n+1)]

    def visit(last,mask,d,r,labels):
        nonlocal nodes,pruned,leaves,stopped
        nodes+=1
        if seconds and time.perf_counter()-started>=seconds:
            stopped=True
            return
        if not mask:
            edge=inst.edges[last][0]
            if edge:
                possible=[c for c,b in labels if b>=edge[2]]
                if possible:
                    leaves+=1
                    archive.add((d+edge[0],r+edge[1],min(possible)),route)
            return
        bd,br,be=bound(last,mask)
        if not math.isfinite(bd):
            pruned+=1
            return
        # Se permiten recargas imaginarias en cualquier punto para la cota:
        # nunca sobreestima las necesarias. Los consumos son enteros.
        bc=min(c+max(0,math.ceil((be-b)/inst.capacity)) for c,b in labels)
        lower=(d+bd,r+br,bc)  # pesos enteros: cota y dominancia exactas
        if any(covers(f,lower) for f,_ in archive.items):
            pruned+=1
            return
        for j in order[last]:
            bit=1<<(j-1)
            edge=inst.edges[last][j]
            if not mask&bit or edge is None:
                continue
            nxt=battery_labels(inst,labels,edge,j)
            if not nxt:
                continue
            route.append(j)
            visit(j,mask^bit,d+edge[0],r+edge[1],nxt)
            route.pop()
            if stopped:
                return

    visit(0,full,0,0,[(0,inst.capacity)])
    info={'status':'time_limit' if stopped else 'complete','nodes':nodes,'pruned':pruned,'leaves':leaves,'bound_cache':bound.cache_info().currsize,'limit_s':seconds}
    bound.cache_clear()
    # Comprobación defensiva del recurso y del arco de vuelta al hub.
    for f,route in archive.items:
        truth=evaluate(inst,route)
        if truth is None or any(abs(a-b)>1e-7 for a,b in zip(f,truth)):
            raise AssertionError('La salida B&B no pasa el evaluador común.')
    return archive,info
