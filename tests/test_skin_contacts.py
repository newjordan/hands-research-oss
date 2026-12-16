import unittest

import numpy as np

from blockout.piano_geometry import PianoScene
from blockout.skin_contacts import key_support, triangle_key_support


class ActualSkinSupportTests(unittest.TestCase):
    def setUp(self):
        self.keys = [dict(pitch=60, x=0., w=.0235, y0=0., l=.15, top=0., black=False),
                     dict(pitch=61, x=.01175, w=.014, y0=.06, l=.09, top=.012, black=True)]

    def test_support_uses_moving_top_and_rejects_underneath_or_off_key(self):
        scene = PianoScene(self.keys, {60: 1.})
        box = 0
        local = np.array([[0., -.12, .00005], [0., -.12, -.025], [.04, -.12, .00005]])
        points = local @ scene.rotations[box].T + scene.origins[box]
        self.assertTrue(key_support(points, [0], 60, scene)['supported'])
        self.assertFalse(key_support(points, [1], 60, scene)['supported'])
        self.assertFalse(key_support(points, [2], 60, scene)['supported'])
        self.assertAlmostEqual(key_support(points, [0], 60, scene)['top_gap_mm'], .05)

    def test_white_contact_occluded_by_tilted_black_key_cannot_count(self):
        scene = PianoScene(self.keys, {60: .6, 61: 1.})
        local = np.array([[.007, -.05, .00005], [0., -.12, .00005]])
        points = local @ scene.rotations[0].T + scene.origins[0]
        self.assertFalse(key_support(points, [0], 60, scene)['supported'])
        result = key_support(points, [0, 1], 60, scene)
        self.assertTrue(result['supported'])
        self.assertEqual(result['vertex'], 1)

    def test_missing_surface_and_nonfinite_tolerance_are_rejected(self):
        scene = PianoScene(self.keys)
        self.assertFalse(key_support(np.empty((0, 3)), [], 60, scene)['supported'])
        with self.assertRaises(ValueError):
            key_support(np.zeros((1, 3)), [0], 60, scene, contact_gap=np.nan)

    def test_triangle_interior_contact_without_any_supported_vertex(self):
        scene = PianoScene(self.keys, {60: 1.})
        local = np.array([[-.04, -.12, .00005], [.04, -.12, .00005], [0., -.20, .00005]])
        points = local @ scene.rotations[0].T + scene.origins[0]
        self.assertFalse(key_support(points, [0, 1, 2], 60, scene)['supported'])
        result = triangle_key_support(points, [[0, 1, 2]], [0, 1, 2], 60, scene)
        self.assertTrue(result['supported'])
        bary = np.asarray(result['barycentric'])
        np.testing.assert_allclose(bary @ points, result['point'], atol=1e-14)
        self.assertAlmostEqual(bary.sum(), 1.)
        self.assertAlmostEqual(result['top_gap_mm'], .05)

    def test_triangle_gap_band_is_not_a_penetration_or_force_certificate(self):
        scene = PianoScene(self.keys)
        points = np.array([[-.002, .02, .001], [.002, .02, .001], [0., .03, -.001]])
        result = triangle_key_support(points, [[0, 1, 2]], [0, 1, 2], 60, scene)
        self.assertTrue(result['supported'])  # Crossing surface: separate clearance gate must FAIL.
        for z in (.001, -.025):
            points[:, 2] = z
            self.assertFalse(triangle_key_support(points, [[0, 1, 2]], [0, 1, 2], 60, scene)['supported'])

    def test_triangle_contact_respects_black_shadow_and_partial_exposure(self):
        scene = PianoScene(self.keys, {60: .6, 61: 1.})
        local = np.array([[.005, -.05, .00005], [.009, -.05, .00005], [.007, -.04, .00005]])
        points = local @ scene.rotations[0].T + scene.origins[0]
        self.assertFalse(triangle_key_support(points, [[0, 1, 2]], [0, 1, 2], 60, scene)['supported'])
        local[0, 0] = -.005  # One exposed piece survives convex-shadow subtraction.
        points = local @ scene.rotations[0].T + scene.origins[0]
        result = triangle_key_support(points, [[0, 1, 2]], [0, 1, 2], 60, scene)
        self.assertTrue(result['supported'])
        self.assertTrue(key_support(np.array([result['point']]), [0], 60, scene)['supported'])

    def test_triangle_region_and_invalid_geometry_fail_closed(self):
        scene = PianoScene(self.keys)
        points = np.array([[-.002, .02, .00005], [.002, .02, .00005], [0., .03, .00005]])
        self.assertFalse(triangle_key_support(points, [[0, 1, 2]], [0, 1], 60, scene)['supported'])
        for triangles in ([[0, 1, 3]], [[0., 1., 2.]]):
            with self.assertRaises(ValueError):
                triangle_key_support(points, triangles, [0, 1, 2], 60, scene)
        with self.assertRaises(ValueError):
            triangle_key_support(points, [[0, 1, 2]], [0, 1, 2], 60, scene, tolerance=np.nan)


    def test_front_band_clips_world_y_on_moving_top_without_changing_solids(self):
        from blockout.rig.skin_envelope import ExposedTopEnvelope
        for depth in (0., 1.):
            scene = PianoScene(self.keys, {60: depth})
            origins, lower, upper = scene.origins.copy(), scene.lower.copy(), scene.upper.copy()
            band = (.015, .025)
            envelope = ExposedTopEnvelope(scene, 60, depth_range=band)
            for y in (.020, .090):
                local = np.array([[-.002, y-.15, .00005], [.002, y-.15, .00005],
                                  [0., y-.15+.001, .00005]])
                points = local @ scene.rotations[0].T + scene.origins[0]
                self.assertTrue(triangle_key_support(points, [[0,1,2]], [0,1,2], 60, scene)['supported'])
                result = triangle_key_support(points, [[0,1,2]], [0,1,2], 60, scene, depth_range=band)
                self.assertEqual(result['supported'], y < .025)
                if result['supported']:
                    self.assertTrue(band[0] <= result['point'][1] <= band[1])
                distance, _ = envelope.distances(points)
                self.assertEqual(envelope.support_slack(points) > 0., y < .025)
                self.assertEqual(float(distance.min()) < 1e-10, y < .025)
            np.testing.assert_array_equal(scene.origins, origins)
            np.testing.assert_array_equal(scene.lower, lower)
            np.testing.assert_array_equal(scene.upper, upper)
            with self.assertRaises(ValueError):
                ExposedTopEnvelope(scene,60,depth_range=(.2,.3))
        for band in ((.03,.02), (.02,.02), (0.,np.nan), (0.,)):
            with self.assertRaises(ValueError):
                ExposedTopEnvelope(scene,60,depth_range=band)


if __name__ == '__main__':
    unittest.main()
