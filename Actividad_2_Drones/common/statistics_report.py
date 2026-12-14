import statistics
from .pareto import Archive, normalize, hv2, hv3, diversity

ALGORITHMS=('exact_bb','geo_heuristic','metaheuristic')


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


