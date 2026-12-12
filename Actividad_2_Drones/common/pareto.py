"""Archivo no dominado: conserva un representante por vector objetivo."""
import math


def dominates(a,b):
    return all(x<=y for x,y in zip(a,b)) and any(x<y for x,y in zip(a,b))


def covers(a,b):
    return all(x<=y for x,y in zip(a,b))


class Archive:
    def __init__(self):
        self.items=[]  # (objetivos, permutación)

    def add(self,f,route):
        if f is None or any(covers(g,f) for g,_ in self.items):
            return False
        self.items=[(g,r) for g,r in self.items if not covers(f,g)]
        self.items.append((tuple(f),tuple(route)))
        return True


def hv2(points, ref=(1.1,1.1)):
    """Área de unión exacta de rectángulos [p,ref] de minimización."""
    ps=sorted(set((p[0],p[1]) for p in points if p[0]<ref[0] and p[1]<ref[1]))
    area=0.0
    best=ref[1]
    for x,y in ps:
        if y<best:
            area+=(ref[0]-x)*(best-y)
            best=y
    return area


def hv3(points, ref=(1.1,1.1,1.1)):
    """Volumen exacto por barrido del tercer objetivo y áreas 2D."""
    ps=[tuple(p) for p in points if all(x<r for x,r in zip(p,ref))]
    levels=sorted(set(p[2] for p in ps))
    volume=0.0
    for k,z in enumerate(levels):
        nxt=levels[k+1] if k+1<len(levels) else ref[2]
        volume+=(nxt-z)*hv2([p[:2] for p in ps if p[2]<=z],ref[:2])
    return volume


def normalize(points,lo,hi):
    return [tuple((v-a)/(b-a if b>a else 1.0) for v,a,b in zip(p,lo,hi)) for p in points]


def diversity(points):
    """Distancia euclídea media entre TODOS los pares de vectores normalizados.

    No equivale a uniformidad ni debe maximizarse aisladamente.
    """
    if len(points)<2:
        return None
    return sum(math.dist(a,b) for i,a in enumerate(points) for b in points[i+1:])/(len(points)*(len(points)-1)/2)
