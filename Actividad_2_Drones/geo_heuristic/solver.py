"""Inserción económica multiarranque en un grafo de visibilidad.

Un arco ya ha superado los predicados geométricos. Cada inserción mantiene
un circuito visible; la batería se comprueba al terminar. No usa distancias
mínimas que atraviesen destinos aún sin visitar.
"""
import random
from common.model import evaluate
from common.pareto import Archive

WEIGHTS=((1,0,0),(0,1,0),(0,0,1),(.5,.5,0),(.7,.1,.2),(.1,.7,.2),(.2,.2,.6),(.34,.33,.33))


def cost(inst,edge,w):
    return w[0]*edge[0]/inst.scales[0]+w[1]*edge[1]/inst.scales[1]+w[2]*edge[2]/(inst.capacity*inst.scales[2])


def construct(inst,w,rng,randomized=True):
    starts=[i for i in range(1,inst.n+1) if inst.edges[0][i] and inst.edges[i][0]]
    if not starts:
        return None
    starts.sort(key=lambda i:cost(inst,inst.edges[0][i],w)+cost(inst,inst.edges[i][0],w))
    first=rng.choice(starts[:min(5,len(starts))]) if randomized else starts[0]
    cycle=[0,first,0]
    remaining=set(range(1,inst.n+1))-{first}
    while remaining:
        moves=[]
        for v in sorted(remaining):
            for k,(a,b) in enumerate(zip(cycle,cycle[1:])):
                av,vb,ab=inst.edges[a][v],inst.edges[v][b],inst.edges[a][b]
                if av and vb:
                    delta=cost(inst,av,w)+cost(inst,vb,w)-cost(inst,ab,w)
                    moves.append((delta,v,k+1))
        if not moves:
            return None
        moves.sort()
        # RCL acotada: reproducible al fijar semilla; cinco réplicas diferentes.
        _,v,pos=rng.choice(moves[:min(3,len(moves))]) if randomized else moves[0]
        cycle.insert(pos,v)
        remaining.remove(v)
    return tuple(cycle[1:-1])


def solve(inst,seed=0,attempts=160,**kwargs):
    rng=random.Random(seed)
    archive=Archive()
    feasible=0
    for k in range(attempts):
        route=construct(inst,WEIGHTS[k%len(WEIGHTS)],rng,randomized=k>=len(WEIGHTS))
        if route is not None:
            f=evaluate(inst,route)
            feasible+=f is not None
            archive.add(f,route)
    return archive,{'status':'heuristic','attempts':attempts,'feasible_candidates':feasible}
