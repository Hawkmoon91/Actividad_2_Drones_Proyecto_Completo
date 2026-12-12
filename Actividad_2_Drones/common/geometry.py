"""Predicados 2D: zonas cerradas; tocar un borde también está prohibido.

El determinante de orientación es un producto vectorial 2D, no escalar.
Las coordenadas se limitan a un dominio acotado y EPS absorbe redondeo.
"""
import math

EPS = 1e-9


def orient(a, b, c):
    return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])


def on_segment(a, b, p):
    return (abs(orient(a, b, p)) <= EPS and
            min(a[0], b[0])-EPS <= p[0] <= max(a[0], b[0])+EPS and
            min(a[1], b[1])-EPS <= p[1] <= max(a[1], b[1])+EPS)


def intersects(a, b, c, d):
    """Intersección inclusiva: cruces, extremos, colinealidad y solapes."""
    o1, o2, o3, o4 = orient(a,b,c), orient(a,b,d), orient(c,d,a), orient(c,d,b)
    if ((o1 > EPS and o2 < -EPS) or (o1 < -EPS and o2 > EPS)) and \
       ((o3 > EPS and o4 < -EPS) or (o3 < -EPS and o4 > EPS)):
        return True
    return ((abs(o1) <= EPS and on_segment(a,b,c)) or
            (abs(o2) <= EPS and on_segment(a,b,d)) or
            (abs(o3) <= EPS and on_segment(c,d,a)) or
            (abs(o4) <= EPS and on_segment(c,d,b)))


def inside(p, polygon):
    """Ray casting con regla semiabierta y frontera incluida."""
    hit = False
    for a,b in zip(polygon, polygon[1:]+polygon[:1]):
        if on_segment(a,b,p):
            return True
        if (a[1] > p[1]) != (b[1] > p[1]):
            x = a[0] + (p[1]-a[1])*(b[0]-a[0])/(b[1]-a[1])
            if x > p[0]:
                hit = not hit
    return hit


def visible(a, b, polygons):
    return not any(inside(a,p) or inside(b,p) or
                   any(intersects(a,b,c,d) for c,d in zip(p,p[1:]+p[:1]))
                   for p in polygons)


def circle_length(a, b, center, radius):
    """Longitud exacta de la parte de un segmento dentro de un disco."""
    dx,dy = b[0]-a[0], b[1]-a[1]
    qx,qy = a[0]-center[0], a[1]-center[1]
    aa = dx*dx+dy*dy
    if aa == 0:
        return 0.0
    bb = 2*(qx*dx+qy*dy)
    cc = qx*qx+qy*qy-radius*radius
    discr = bb*bb-4*aa*cc
    if discr <= 0:
        return 0.0
    root = math.sqrt(discr)
    lo,hi = max(0,(-bb-root)/(2*aa)), min(1,(-bb+root)/(2*aa))
    return max(0,hi-lo)*math.sqrt(aa)
