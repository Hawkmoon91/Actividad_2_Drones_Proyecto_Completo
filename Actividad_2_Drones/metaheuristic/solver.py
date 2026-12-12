"""Simulated annealing multipeso con archivo Pareto externo sin truncar.

Se evalúan todos los candidatos factibles para el archivo, incluso si SA
rechaza el movimiento. Las ponderaciones guían la exploración, pero el
resultado se filtra por dominancia tridimensional.
"""
import math
import random
from common.model import evaluate
from common.pareto import Archive
from geo_heuristic.solver import solve as geometric, WEIGHTS


def scalar(inst,f,w):
    return sum(a*b/c for a,b,c in zip(w,f,inst.scales))


def solve(inst,seed=0,iterations=24000,attempts=160,**kwargs):
    rng=random.Random(seed)
    archive,init=geometric(inst,seed,attempts)
    if not archive.items:
        return archive,{'status':'no_feasible_seed','iterations':0}
    # Ocho cadenas; cada una comienza desde el mejor punto conocido para su peso.
    accepted=feasible=0
    steps=max(1,iterations//len(WEIGHTS))
    for w in WEIGHTS:
        f,route=min(archive.items,key=lambda x:scalar(inst,x[0],w))
        for k in range(steps):
            candidate=list(route)
            i,j=sorted(rng.sample(range(inst.n),2))
            move=rng.randrange(3)
            if move==0:
                candidate[i],candidate[j]=candidate[j],candidate[i]
            elif move==1:
                candidate[i:j+1]=reversed(candidate[i:j+1])
            else:
                candidate.insert(j,candidate.pop(i))
            g=evaluate(inst,candidate)
            if g is None:
                continue
            feasible+=1
            archive.add(g,candidate)
            delta=scalar(inst,g,w)-scalar(inst,f,w)
            temp=0.04*(0.00005/0.04)**(k/max(1,steps-1))
            if delta<=0 or rng.random()<math.exp(-delta/temp):
                route,f=tuple(candidate),g
                accepted+=1
    return archive,{'status':'heuristic','iterations':steps*len(WEIGHTS),'feasible_candidates':feasible,'accepted':accepted,'initial_front':init}
