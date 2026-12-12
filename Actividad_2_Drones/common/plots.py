"""Gráficas SVG sin dependencias; los datos proceden de summary.json.

Cada normalización es compartida por todos los métodos y réplicas de la
misma instancia. Las figuras no agregan fronteras de cinco réplicas como si
fueran la salida de una sola ejecución: cada color muestra la réplica 101.
"""
import html
import math
from pathlib import Path

COLORS={'exact_bb':'#125a9c','geo_heuristic':'#d97706','metaheuristic':'#16806a'}
NAMES={'exact_bb':'B&B','geo_heuristic':'Geométrico','metaheuristic':'SA'}


def line_chart(path,summary,field,title,ylabel,log=False):
    width,height=840,460
    left,top,right,bottom=95,60,35,85
    pw,ph=width-left-right,height-top-bottom
    values=[s[field] for s in summary if s[field] is not None]
    if not values:
        return
    transform=(lambda v:math.log10(max(v,1e-6))) if log else (lambda v:v)
    lo=min(map(transform,values)) if log else 0
    hi=max(map(transform,values))
    if hi==lo:
        hi=lo+1
    hi+=(hi-lo)*.1
    if log:
        lo-=(hi-lo)*.1
    xx=lambda n:left+(n-10)/15*pw
    yy=lambda v:top+ph-(transform(v)-lo)/(hi-lo)*ph
    s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
       '<rect width="100%" height="100%" fill="white"/>',
       '<g font-family="Arial,sans-serif" font-size="15" fill="#202b3c">',
       f'<text x="{width/2}" y="28" text-anchor="middle" font-size="21">{html.escape(title)}</text>']
    for k in range(6):
        y=top+ph-k*ph/5
        v=lo+(hi-lo)*k/5
        label=f'{10**v:.3g}' if log else f'{v:.3g}'
        s += [f'<path d="M {left},{y} H {width-right}" stroke="#dde3ea"/>',f'<text x="{left-12}" y="{y+5}" text-anchor="end">{label}</text>']
    for n in (10,15,20,25):
        s.append(f'<text x="{xx(n)}" y="{top+ph+25}" text-anchor="middle">{n}</text>')
    for ai,alg in enumerate(COLORS):
        rows=sorted((r for r in summary if r['algorithm']==alg and r[field] is not None),key=lambda r:r['N'])
        pts=' '.join(f'{xx(r["N"])},{yy(r[field])}' for r in rows)
        s.append(f'<polyline points="{pts}" fill="none" stroke="{COLORS[alg]}" stroke-width="3"/>')
        for r in rows:
            x,y=xx(r['N']),yy(r[field])
            if log and alg=='exact_bb' and not r['complete']:
                s.append(f'<polygon points="{x},{y-6} {x+6},{y} {x},{y+6} {x-6},{y}" fill="white" stroke="{COLORS[alg]}" stroke-width="2"/>')
            else:
                s.append(f'<circle cx="{x}" cy="{y}" r="5" fill="{COLORS[alg]}"/>')
        x=150+ai*230
        s.append(f'<rect x="{x}" y="{height-30}" width="18" height="5" fill="{COLORS[alg]}"/><text x="{x+25}" y="{height-22}">{html.escape(NAMES[alg])}</text>')
    if log:
        s.append('<text x="420" y="48" text-anchor="middle" font-size="14">Rombos: B&amp;B alcanza el límite de 5 s, sin certificado.</text>')
    s += [f'<text x="{left+pw/2}" y="{height-52}" text-anchor="middle">N destinos</text>',
          f'<text transform="translate(24,{top+ph/2}) rotate(-90)" text-anchor="middle">{html.escape(ylabel)}</text>', '</g></svg>']
    Path(path).write_text('\n'.join(s),encoding='utf-8')


def pareto_svg(path,runs,n):
    chosen=[r for r in runs if r['N']==n and r['seed']==101]
    points=[p['objectives'] for r in chosen for p in r['solutions']]
    lo=[min(p[k] for p in points) for k in range(2)]
    hi=[max(p[k] for p in points) for k in range(2)]
    span=[max(hi[k]-lo[k],1) for k in range(2)]
    xx=lambda d:80+650*(d-lo[0])/span[0]
    yy=lambda risk:360-290*(risk-lo[1])/span[1]
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="850" height="470">','<rect width="100%" height="100%" fill="white"/><g font-family="Arial,sans-serif" font-size="14">',f'<text x="425" y="28" text-anchor="middle" font-size="20">Frontera observada N={n}, semilla 101</text>']
    for k in range(5):
        x=80+650*k/4;y=360-290*k/4
        s.extend([f'<path d="M{x},70 V360 M80,{y} H730" stroke="#e1e6ec"/>',f'<text x="{x}" y="385" text-anchor="middle">{lo[0]+span[0]*k/4:.0f}</text>',f'<text x="70" y="{y+4}" text-anchor="end">{lo[1]+span[1]*k/4:.0f}</text>'])
    for ai,r in enumerate(chosen):
        for p in r['solutions']:
            d,risk,c=p['objectives']
            s.append(f'<circle cx="{xx(d)}" cy="{yy(risk)}" r="{3+c*.7}" fill="{COLORS[r["algorithm"]]}" fill-opacity="0.55" stroke="{COLORS[r["algorithm"]]}"/>')
        s.append(f'<text x="{90+ai*225}" y="450" fill="{COLORS[r["algorithm"]]}">{html.escape(NAMES[r["algorithm"]])}</text>')
    s+=['<text x="425" y="413" text-anchor="middle">Distancia (100 m); radio del punto = 3 + 0,7 recargas</text>','<text transform="translate(18,225) rotate(-90)" text-anchor="middle">Riesgo sintético</text>','</g></svg>']
    Path(path).write_text('\n'.join(s),encoding='utf-8')


def route_svg(path,inst,sol):
    scale=6
    pt=lambda p:(40+p[0]*scale,650-p[1]*scale)
    coords=lambda ps:' '.join(f'{pt(p)[0]},{pt(p)[1]}' for p in ps)
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="720" height="740">','<rect width="100%" height="100%" fill="white"/><g font-family="Arial,sans-serif" font-size="13">',f'<text x="360" y="25" text-anchor="middle" font-size="20">Ruta de compromiso N={inst.n}</text>']
    for z in inst.data['sensitive']:
        x,y=pt(z['center'])
        s.append(f'<circle cx="{x}" cy="{y}" r="{z["radius"]*scale}" fill="#fee7b5" fill-opacity="0.8"/>')
    for p in inst.polygons:
        s.append(f'<polygon points="{coords(p)}" fill="#f0b3b8" stroke="#9b2330"/>')
    seq=[0]+sol['route']+[0]
    s.append(f'<polyline points="{coords([inst.points[i] for i in seq])}" fill="none" stroke="#16806a" stroke-width="2.5"/>')
    for i,p in enumerate(inst.points):
        x,y=pt(p)
        color='#bd1e31' if i in sol['recharge_at'] else '#253e62'
        if inst.chargers[i]:
            s.append(f'<rect x="{x-5}" y="{y-5}" width="10" height="10" fill="{color}"/>')
        else:
            s.append(f'<circle cx="{x}" cy="{y}" r="5" fill="{color}"/>')
        s.append(f'<text x="{x+7}" y="{y-6}">{i}</text>')
    s+=['<text x="35" y="690">Rojo: recarga usada; cuadrado: cargador; 0: hub</text>','<text x="35" y="715">Polígono rosa: no-fly; disco amarillo: zona sensible</text>','</g></svg>']
    Path(path).write_text('\n'.join(s),encoding='utf-8')
