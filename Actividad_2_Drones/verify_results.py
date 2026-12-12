"""Validación integral de resultados guardados, sin repetir experimentos."""
import json
import math
from pathlib import Path
from common.model import Instance,solution
from common.pareto import dominates,hv3,normalize


def main():
    root=Path(__file__).resolve().parent
    runs=json.loads((root/'results/runs.json').read_text(encoding='utf-8'))
    norms=json.loads((root/'results/normalization.json').read_text(encoding='utf-8'))
    summary=json.loads((root/'results/summary.json').read_text(encoding='utf-8'))
    assert len(runs)==60,'Se requieren 60 ejecuciones.'
    checked=0
    for n in (10,15,20,25):
        inst=Instance.load(root/f'instances/N{n:02d}.json')
        for alg in ('exact_bb','geo_heuristic','metaheuristic'):
            group=[r for r in runs if r['N']==n and r['algorithm']==alg]
            assert sorted(r['seed'] for r in group)==[101,102,103,104,105]
            for r in group:
                assert r['solutions'],'No hay solución factible.'
                assert r['time_s']>0 and r['peak_rss_mib']>0
                for s in r['solutions']:
                    truth=solution(inst,s['route'])
                    assert all(abs(a-b)<1e-7 for a,b in zip(s['objectives'],truth['objectives']))
                    assert s['recharge_at']==truth['recharge_at']
                    checked+=1
                fs=[s['objectives'] for s in r['solutions']]
                assert all(not dominates(a,b) for i,a in enumerate(fs) for j,b in enumerate(fs) if i!=j)
                no=norms[str(n)]
                assert math.isclose(hv3(normalize(fs,no['lo'],no['hi'])),r['hv3'],rel_tol=1e-10)
        # Un certificado exacto debe cubrir toda salida heurística observada.
        for exact in [r for r in runs if r['N']==n and r['algorithm']=='exact_bb' and r['info']['status']=='complete']:
            exactfs=[s['objectives'] for s in exact['solutions']]
            for r in [r for r in runs if r['N']==n]:
                for s in r['solutions']:
                    assert any(all(x<=y+1e-7 for x,y in zip(f,s['objectives'])) for f in exactfs)
    assert len(summary)==12
    print(f'OK: 60 ejecuciones, {checked} soluciones factibles, archivos no dominados y HV3 comprobados.')


if __name__=='__main__':
    main()
