import unittest

import numpy as np

from blockout.skin import Skin, clean_hand_weights, rotation_between
from blockout.subdivision import catmull_clark
from blockout.rig.hand import HandRig, rotvec
from blockout.rig.skin_pad import RenderedPadModel


class SkinTests(unittest.TestCase):
    def test_other_hand_weight_is_migrated_to_matching_bone(self):
        weights = np.array([[.0006, .9594, .04], [.8, .1, .1]])
        names = ['finger3-1.L', 'finger2-1.R', 'finger3-1.R']
        with self.assertRaises(ValueError):
            clean_hand_weights(weights, names)  # left-owned row lacks finger2-1.L
        weights = weights[:1]
        clean, repairs = clean_hand_weights(weights, names)
        np.testing.assert_allclose(clean, [[0., .9594, .0406]])
        self.assertEqual(repairs[0]['to'], 'finger3-1.R')
        np.testing.assert_array_equal(weights, [[.0006, .9594, .04]])

    def test_exported_skin_keeps_mixed_joint_vertices(self):
        skin = Skin('R', scale=1.)
        self.assertGreater(np.count_nonzero((skin.weights > 1e-6).sum(1) > 1), 200)
        np.testing.assert_allclose(skin.weights.sum(1), 1., atol=1e-12)
        for finger in range(1, 6):
            self.assertGreater(len(skin.affected(finger)), 100)
        self.assertGreater(len(skin.triangles), len(skin.vertices))

    def test_pose_translation_moves_every_skin_vertex_equally(self):
        for side in ('L', 'R'):
            skin = Skin(side, scale=.7284)
            root, position = skin.sk.rest_root()
            elbow = position + [0., -.3, .05]
            angles = {'finger2-1': {'flex': .4, 'abd': -.1}, 'finger2-2': {'flex': .6}}
            before = skin.pose(root, position, angles, elbow)
            offset = np.array([.11, -.07, .03])
            after = skin.pose(root, position + offset, angles, elbow + offset)
            np.testing.assert_allclose(after - before, np.tile(offset, (len(before), 1)), atol=1e-12)

    def test_rotation_handles_opposed_and_aligned_arm_axes(self):
        for first, second in (([0., 1., 0.], [0., -1., 0.]),
                              ([1., 0., 0.], [1., 0., 0.]),
                              ([0., 1., 0.], [0., 0., 1.])):
            rotation = rotation_between(first, second)
            np.testing.assert_allclose(rotation @ first, second, atol=1e-12)
            np.testing.assert_allclose(rotation.T @ rotation, np.eye(3), atol=1e-12)
            self.assertAlmostEqual(np.linalg.det(rotation), 1.)

    def test_invalid_pose_or_scale_is_rejected(self):
        for scale in (0., -1., float('nan')):
            with self.assertRaises(ValueError):
                Skin('L', scale=scale)
        skin = Skin('L', scale=1.)
        root, position = skin.sk.rest_root()
        with self.assertRaises(ValueError):
            skin.pose(root, position, {}, position)

    def test_rendered_pad_rows_equal_complete_production_skin(self):
        import os
        from unittest.mock import patch
        for side in ('L', 'R'):
            skin = Skin(side, scale=.7284)
            with patch.dict(os.environ, {'HAND_SCALE': '.7284'}):
                rig = HandRig(side)
            op, _ = catmull_clark(len(skin.vertices), skin.faces, 2, limit=True)
            w = np.asarray(op @ skin.weights)
            ids = [int(np.flatnonzero(w[:, skin.bone_index[f'finger{f}-3']] > .2)[7])
                   for f in range(1, 6)]
            root, pos = skin.sk.rest_root()
            elbow = pos + [0., -.30, .04]
            model = RenderedPadModel(skin, op, ids, elbow)
            x = np.r_[pos + [.004, -.002, .005], [.02, -.03, .01], rig.q_rest]
            full = op @ skin.pose(rotvec(x[3:6]) @ root, x[:3], rig.angles(x), elbow)
            points = model.points(rig, x, root)
            for f, i in enumerate(ids):
                np.testing.assert_allclose(points[f], full[i], atol=1e-14)
            target = points[1] + [0., 0., .001]
            weights = [0., 1., 0., 0., 0.]
            W = dict(comfort=0., couple=0., env=0., root_pos=0., root_rot=0., self_collision=0., skin_pad_model=model)
            residual, _ = rig.residuals(x, root, x[:3], [None, target, None, None, None], weights, None, None, W, None)
            np.testing.assert_allclose(residual[:3], [0., 0., -.001], atol=1e-14)
            a, b = rig.sl[1:3]
            residual = rig.finger_residuals(1, x[6+a:6+b], x, root, target, 1., None, W, None)
            np.testing.assert_allclose(residual[:3], [0., 0., -.001], atol=1e-14)

    def test_empty_rendered_pad_and_invalid_witness_fail_closed(self):
        skin = Skin('L', scale=.7284)
        op, _ = catmull_clark(len(skin.vertices), skin.faces, 2, limit=True)
        model = RenderedPadModel(skin, op, [None]*5, [0., -.3, 0.])
        self.assertFalse(model.fingers)
        for witness in (-1, op.shape[0], 1.5, True):
            with self.assertRaises(ValueError):
                RenderedPadModel(skin, op, [witness, None, None, None, None], [0., -.3, 0.])

    def test_rendered_points_follow_exact_two_bone_elbow_when_wrist_moves(self):
        import os
        from unittest.mock import patch
        from blockout.rig.skin_contact import continuous_elbow
        for side in ('L','R'):
            skin=Skin(side,scale=.7284)
            with patch.dict(os.environ,{'HAND_SCALE':'.7284'}):
                rig=HandRig(side)
            op,_=catmull_clark(len(skin.vertices),skin.faces,2,limit=True)
            root,pos=skin.sk.rest_root()
            shoulder=pos+[-.15,-.4,.2];elbow=pos+[-.1,-.25,-.1]
            ids=[int(np.flatnonzero(np.asarray(op @ skin.weights)[:,skin.bone_index[f'finger{f}-3']]>.2)[7])
                 for f in range(1,6)]
            model=RenderedPadModel(skin,op,ids,elbow,shoulder)
            x=np.r_[pos+[.012,.03,-.006],[.02,-.03,.01],rig.q_rest]
            expected_elbow=continuous_elbow(shoulder,x[:3],elbow)
            full=op @ skin.pose(rotvec(x[3:6]) @ root,x[:3],rig.angles(x),expected_elbow)
            actual=model.points(rig,x,root)
            for digit,idx in enumerate(ids):
                np.testing.assert_allclose(actual[digit],full[idx],atol=1e-14)
            with self.assertRaises(ValueError):
                RenderedPadModel(skin,op,ids,elbow,[float('nan'),0.,0.])


if __name__ == '__main__':
    unittest.main()
