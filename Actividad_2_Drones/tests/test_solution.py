"""Pruebas de corrección: oráculos independientes y casos límite relevantes.

Ejecutar: python -m unittest discover -s tests -v
No comparan solo el código consigo mismo: la recarga se contrasta con DP y
B&B con todas las permutaciones de problemas pequeños.
"""
import copy
import itertools
import math
import random
import unittest
from pathlib import Path
from common.geometry import intersects,inside,visible,circle_length
from common.model import Instance,evaluate,recharge_plan
from common.pareto import Archive,dominates,hv2,hv3,diversity
from exact_bb.solver import solve as exact, make_bounds
from geo_heuristic.solver import solve as geometric
from metaheuristic.solver import solve as anneal


def small(n=6,seed=17):
    rng=random.Random(seed)
    return Instance({'name':'small','hub':{'xy':[0,0]},
        'destinations':[{'xy':[rng.uniform(1,35),rng.uniform(1,35)],'charger':i%3!=1} for i in range(n)],
        'no_fly':[],'sensitive':[{'center':[12,15],'radius':10,'weight':3}],
        'battery_capacity':65,'wind':.28,'scales':[250,500,10]})


def recharge_dp(inst,route):
    """Oráculo O(N²): camino mínimo en posiciones elegibles de la ruta."""
    seq=[0]+list(route)+[0]
    energies=[]
    for a,b in zip(seq,seq[1:]):
        if inst.edges[a][b] is None:
            return None
        energies.append(inst.edges[a][b][2])
    dp=[math.inf]*len(seq);dp[0]=0
    for j in range(1,len(seq)):
        if j!=len(seq)-1 and not inst.chargers[seq[j]]:
            continue
        for i in range(j):
            if dp[i]<math.inf and sum(energies[i:j])<=inst.capacity:
                dp[j]=min(dp[j],dp[i]+(j!=len(seq)-1))
    return None if dp[-1]==math.inf else dp[-1]


def brute(inst):
    result=Archive()
    for route in itertools.permutations(range(1,inst.n+1)):
        f=evaluate(inst,route)
        if f is not None:
            result.add(f,route)
    return result


def objective_set(archive):
    return {tuple(round(v,7) for v in f) for f,_ in archive.items}


class GeometryTests(unittest.TestCase):
    def test_intersection_edge_cases(self):
        self.assertTrue(intersects((0,0),(2,2),(0,2),(2,0)))
        self.assertTrue(intersects((0,0),(2,0),(2,0),(3,1)))
        self.assertTrue(intersects((0,0),(3,0),(1,0),(4,0)))
        self.assertFalse(intersects((0,0),(1,0),(2,0),(3,0)))
        self.assertFalse(intersects((0,0),(1,0),(0,1),(1,1)))
        self.assertTrue(intersects((1,0),(1,0),(0,0),(2,0)))

    def test_closed_polygon_and_concave(self):
        p=[(0,0),(3,0),(3,3),(2,1),(0,3)]
        self.assertTrue(inside((1,1),p))
        self.assertTrue(inside((0,0),p))
        self.assertFalse(inside((2,2.5),p))
        self.assertFalse(visible((-1,0),(4,0),[p]))
        self.assertFalse(visible((-1,-1),(0,0),[p]))
        self.assertFalse(visible((.5,.5),(1,1),[p]))
        self.assertTrue(visible((-1,-1),(4,-1),[p]))

    def test_exact_circle_length(self):
        self.assertAlmostEqual(circle_length((-2,0),(2,0),(0,0),1),2)
        self.assertAlmostEqual(circle_length((-.5,0),(.5,0),(0,0),1),1)
        self.assertEqual(circle_length((-2,1),(2,1),(0,0),1),0)
        self.assertEqual(circle_length((0,0),(0,0),(0,0),1),0)


class BatteryAndModelTests(unittest.TestCase):
    def test_greedy_against_dp_all_permutations(self):
        for seed in (17,29):
            inst=small(6,seed)
            for route in itertools.permutations(range(1,7)):
                self.assertEqual(recharge_plan(inst,route),recharge_dp(inst,route))

    def test_return_edge_and_exact_capacity(self):
        inst=Instance({'hub':{'xy':[0,0]},'destinations':[{'xy':[3,0],'charger':True},{'xy':[6,0],'charger':False}], 'no_fly':[],'wind':0,'battery_capacity':9})
        self.assertEqual(evaluate(inst,(1,2))[2],1)
        self.assertEqual(recharge_plan(inst,(1,2),True),[1])
        inst.capacity=8
        self.assertIsNone(evaluate(inst,(1,2)))
        inst.capacity=12
        self.assertEqual(evaluate(inst,(1,2))[2],0)

    def test_directed_consumption_and_invalid_tours(self):
        inst=small()
        self.assertTrue(any(inst.edges[i][j][2]!=inst.edges[j][i][2] for i in range(7) for j in range(7) if i!=j and inst.edges[i][j] and inst.edges[j][i]))
        self.assertIsNone(evaluate(inst,(1,1,2,3,4,5)))
        self.assertIsNone(evaluate(inst,(1,2)))

    def test_fixed_point_sums_do_not_depend_on_order(self):
        inst=small()
        route=(1,2,3,4,5,6)
        forward=evaluate(inst,route)
        backward=evaluate(inst,tuple(reversed(route)))
        if forward is not None and backward is not None:
            self.assertEqual(forward[:2],backward[:2])
        self.assertTrue(all(isinstance(e[k],int) for row in inst.edges for e in row if e for k in (0,1,2)))

    def test_bad_input_rejected(self):
        data=small().data
        for key,val in [('battery_capacity',0),('wind',1),('scales',[1,0,1])]:
            d=copy.deepcopy(data);d[key]=val
            with self.assertRaises(ValueError):
                Instance(d)
        d=copy.deepcopy(data);d['no_fly']=[[[-1,-1],[1,-1],[1,1],[-1,1]]]
        with self.assertRaises(ValueError):
            Instance(d)
        d=copy.deepcopy(data);d['no_fly']=[[[50,50],[60,60],[50,60],[60,50]]]
        with self.assertRaises(ValueError):
            Instance(d)


class OptimizerTests(unittest.TestCase):
    def test_bb_equals_exhaustive_front_for_three_instances(self):
        for seed in (17,29,53):
            inst=small(6,seed)
            expected=brute(inst)
            actual,info=exact(inst,seed=seed,seconds=0,attempts=8)
            self.assertEqual(info['status'],'complete')
            self.assertEqual(objective_set(actual),objective_set(expected))

    def test_bounds_below_every_completion(self):
        inst=small(5)
        bound=make_bounds(inst)
        for route in itertools.permutations(range(1,6)):
            for cut in range(5):
                last=route[cut-1] if cut else 0
                suffix=route[cut:]+(0,)
                edges=[inst.edges[a][b] for a,b in zip((last,)+suffix,suffix)]
                if any(e is None for e in edges):
                    continue
                mask=sum(1<<(i-1) for i in route[cut:])
                lower=bound(last,mask)
                for k in range(3):
                    self.assertLessEqual(lower[k],sum(e[k] for e in edges)+1e-8)

    def test_sa_reproducibility_and_preserved_seed_front(self):
        inst=small()
        base,_=geometric(inst,seed=101,attempts=24)
        a,_=anneal(inst,seed=101,attempts=24,iterations=800)
        b,_=anneal(inst,seed=101,attempts=24,iterations=800)
        self.assertEqual(a.items,b.items)
        for f,_ in base.items:
            self.assertTrue(any(all(x<=y+1e-8 for x,y in zip(g,f)) for g,_ in a.items))

    def test_dataset_witnesses_and_no_fly(self):
        root=Path(__file__).resolve().parents[1]
        for path in (root/'instances').glob('N*.json'):
            inst=Instance.load(path)
            self.assertGreaterEqual(len(inst.polygons),3)
            self.assertEqual(inst.n,int(path.stem[1:]))
            self.assertIsNotNone(evaluate(inst,inst.data['feasibility_witness']['route']))


class MetricTests(unittest.TestCase):
    def test_dominance_and_duplicate_removal(self):
        self.assertTrue(dominates((1,2,3),(2,2,3)))
        self.assertFalse(dominates((1,2,3),(1,2,3)))
        self.assertFalse(dominates((1,3,3),(2,2,3)))
        a=Archive();a.add((1,2,3),(1,));a.add((1,2,3),(2,))
        self.assertEqual(len(a.items),1)

    def test_hypervolume_known_overlap(self):
        self.assertAlmostEqual(hv2([(1,2),(2,1)],(3,3)),3)
        self.assertAlmostEqual(hv3([(1,2,1),(2,1,2)],(3,3,3)),5)
        self.assertEqual(hv3([]),0)
        self.assertEqual(hv3([(4,4,4)],(3,3,3)),0)
        self.assertAlmostEqual(hv2([(1,2),(1,2),(2,2)],(3,3)),2)

    def test_diversity_uses_all_pairs(self):
        self.assertIsNone(diversity([(0,0,0)]))
        self.assertEqual(diversity([(0,0,0),(1,0,0),(0,1,0)]),(2+math.sqrt(2))/3)


if __name__=='__main__':
    unittest.main()
