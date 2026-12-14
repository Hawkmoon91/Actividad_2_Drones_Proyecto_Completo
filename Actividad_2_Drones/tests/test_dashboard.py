"""Validación de los datos, planes físicos y exportación autónoma del panel."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from common.dashboard import prepare_payload,render_html,build_dashboard,battery_profile
from common.model import Instance

ROOT=Path(__file__).resolve().parents[1]


class DashboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.paths=sorted((ROOT/'instances').glob('N*.json'))
        cls.payload=prepare_payload(ROOT/'results',cls.paths)

    def test_reference_certification_and_abc(self):
        p=self.payload
        self.assertEqual(p['run_count'],len(p['runs']))
        self.assertGreater(p['recorded_routes'],0)
        for n in p['sizes']:
            certified=any(r['N']==n and r['algorithm']=='exact_bb' and r['info']['status']=='complete' for r in p['runs'])
            self.assertEqual(p['references'][str(n)]['kind'],'certified' if certified else 'observed')
        letters=[x['label'] for x in p['references']['10']['abc']]
        self.assertEqual(letters,[chr(65+i) for i in range(len(letters))])

    def test_every_saved_route_has_a_physical_battery_profile(self):
        for path in self.paths:
            inst=Instance.load(path)
            for run in self.payload['runs']:
                if run['N']!=inst.n:continue
                for sol in run['solutions']:
                    profile=battery_profile(inst,sol)
                    self.assertEqual(len(profile),inst.n+1)
                    self.assertEqual(profile[-1]['to'],0)
                    self.assertTrue(all(x['arrival']>=0 for x in profile))
                    self.assertEqual(sum(x['charged'] for x in profile),sol['objectives'][2])

    def test_invalid_recharge_plan_rejected(self):
        inst=Instance.load(self.paths[0])
        sol=copy.deepcopy(self.payload['runs'][0]['solutions'][0])
        sol['recharge_at']=[0]
        with self.assertRaises(ValueError):battery_profile(inst,sol)

    def test_self_contained_html_and_safe_data_embedding(self):
        p=copy.deepcopy(self.payload)
        p['environment']['cpu_model']='</script><script>alert(1)</script>'
        h=render_html(p)
        self.assertNotIn('__PAYLOAD__',h)
        self.assertNotIn('</script><script>alert(1)</script>',h)
        data=h.split('<script id="experiment-data" type="application/json">',1)[1].split('</script>',1)[0]
        self.assertEqual(json.loads(data)['environment']['cpu_model'],p['environment']['cpu_model'])
        self.assertNotIn('<script src=',h)
        self.assertNotIn('fetch(',h)

    def test_generation_preserves_experiment_bytes(self):
        names=('runs.json','summary.json','normalization.json','environment.json')
        originals={name:(ROOT/'results'/name).read_bytes() for name in names}
        with tempfile.TemporaryDirectory() as tmp:
            dst=Path(tmp)
            for name,data in originals.items():(dst/name).write_bytes(data)
            html=build_dashboard(dst,self.paths)
            self.assertTrue(html.exists())
            self.assertTrue((dst/'resumen_legible.csv').read_bytes().startswith(b'\xef\xbb\xbf'))
            for name,data in originals.items():self.assertEqual((dst/name).read_bytes(),data)


if __name__=='__main__':unittest.main()
