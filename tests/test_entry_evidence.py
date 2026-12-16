"""Fail-closed receipt controls; no geometry replay or piano hardware claims."""
import copy
import unittest

from blockout.rig.entry_evidence import validate_entry_evidence


class EntryEvidenceTests(unittest.TestCase):
    def fixture(self):
        c = dict(times=[0., 1.], roles=[[1, 0]],
                 coordinates=[[0.] * 4 for _ in range(2)],
                 velocities=[[0.] * 4 for _ in range(2)],
                 accelerations=[[0.] * 4 for _ in range(2)])
        context = dict(duties=[dict(source=1, pitch=60, start=0., end=1.)],
                       attack_lead=0., release_tail=0., coordinate_count=4,
                       self_pair_count=1)
        names = ['thumb', 'contact:1:0', 'ownership:1:0', 'self:0']
        names += [f'{kind}:{f}' for kind in ('upper', 'bed', 'depression') for f in range(5)]
        def check(name):
            return dict(name=name, status='certified', evaluated_cells=1,
                        partition_fraction=dict(certified=1., witnessed_violation=0., unresolved=0.),
                        cells=[dict(start=0., end=1., status='certified')])
        def item(**kw):
            return dict(**kw, allowed=[60, None, None, None, None], active=[[1, 0]],
                        checks=[check(n) for n in names], status='certified', evaluated_cells=len(names))
        cells = [item(start=0., end=1.)]
        boundaries = [item(time=t) for t in (0., 1.)]
        count = 3 * len(names) + 1
        r = dict(schema='native-proxy-entry-path/v1', status='certified',
                 roles=c['roles'], c2_by_shared_knot_jets=True,
                 contact_enclosure='mean_value', performance_accepted=False,
                 native_roundoff_certified=False, exterior_splice_certified=False,
                 physical_note_on_certified=False, evaluated_cells=count,
                 schedule=dict(cells=[{k:v for k,v in cells[0].items() if k in ('start','end','allowed','active')}],
                               boundaries=[{k:v for k,v in b.items() if k in ('time','allowed','active')} for b in boundaries]),
                 segments=[dict(index=0, start=0., end=1., duration=1., cells=cells,
                                boundaries=boundaries, kinematics=check('kinematics'),
                                status='certified', evaluated_cells=count)])
        return c, r, context

    def test_complete_receipt(self):
        c, r, ctx = self.fixture()
        result = validate_entry_evidence(c, r, **ctx)
        self.assertEqual(result['status'], 'certified')
        self.assertEqual(result['checked_subgrades'], 58)
        self.assertEqual(result['continuous_certificate_leafs'], 58)

    def test_incomplete_or_contradictory_receipts_are_rejected(self):
        mutations = {
            'empty segments': lambda c,r,x: r.update(segments=[]),
            'missing check': lambda c,r,x: r['segments'][0]['cells'][0]['checks'].pop(),
            'duplicate check': lambda c,r,x: r['segments'][0]['cells'][0]['checks'].append(copy.deepcopy(r['segments'][0]['cells'][0]['checks'][0])),
            'missing boundary': lambda c,r,x: r['segments'][0]['boundaries'].pop(),
            'empty leaves': lambda c,r,x: r['segments'][0]['kinematics'].update(cells=[]),
            'coverage gap': lambda c,r,x: r['segments'][0]['kinematics']['cells'][0].update(end=.5),
            'coverage overlap': lambda c,r,x: r['segments'][0]['kinematics']['cells'].append(dict(start=.5,end=1.,status='certified')),
            'nonfinite leaf': lambda c,r,x: r['segments'][0]['kinematics']['cells'][0].update(end=float('nan')),
            'leaf contradiction': lambda c,r,x: r['segments'][0]['kinematics']['cells'][0].update(status='unresolved'),
            'invented status': lambda c,r,x: r['segments'][0]['kinematics']['cells'][0].update(status='perfect'),
            'partition lie': lambda c,r,x: r['segments'][0]['kinematics']['partition_fraction'].update(certified=.5),
            'budget count lie': lambda c,r,x: r.update(evaluated_cells=0),
            'nonfinite knot': lambda c,r,x: c['coordinates'][0].__setitem__(3,float('inf')),
            'missing jet': lambda c,r,x: c['velocities'].pop(),
            'missing duty': lambda c,r,x: x['duties'].append(dict(source=2,pitch=62,start=.5,end=.8)),
            'duplicate role': lambda c,r,x: c['roles'].append([1,0]),
            'scope promotion': lambda c,r,x: r.update(physical_note_on_certified=True),
            'scope type confusion': lambda c,r,x: r.update(physical_note_on_certified=0),
            'policy change': lambda c,r,x: r['segments'][0]['cells'][0]['allowed'].__setitem__(0,None),
        }
        for name, mutate in mutations.items():
            with self.subTest(name=name):
                c, r, ctx = self.fixture()
                mutate(c,r,ctx)
                with self.assertRaises(ValueError):
                    validate_entry_evidence(c,r,**ctx)

    def test_unresolved_and_violation_are_not_certified(self):
        for state in ('unresolved','witnessed_violation'):
            c, r, ctx = self.fixture()
            k = r['segments'][0]['kinematics']
            k['cells'][0]['status'] = k['status'] = state
            k['partition_fraction'] = {s:float(s == state) for s in ('certified','witnessed_violation','unresolved')}
            r['segments'][0]['status'] = r['status'] = state
            self.assertEqual(validate_entry_evidence(c,r,**ctx)['status'],state)


if __name__ == '__main__':
    unittest.main()
