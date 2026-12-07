"""
Tests for mk_vtk.synthetic.

Created: 2026.12.07
Updated: 2026.12.07
"""

import numpy as np

from mk_vtk import skeleton, synthetic


def test_ball_and_tubes():
    vol = synthetic.ball_and_tubes()
    assert vol.shape == (80, 80, 40)
    assert vol.dtype == np.uint8
    assert vol[40, 40, 20] == 200       # ball centre
    assert vol[2, 40, 20] == 200        # tube along x, far from the ball
    assert vol[10, 10, 30] == 200       # diagonal tube (x == y), 10 mm above the centre
    assert vol[5, 70, 5] < 100          # background
    assert (vol > 100).sum() == 9898


def test_ball_and_tubes_is_reproducible():
    np.testing.assert_array_equal(synthetic.ball_and_tubes(), synthetic.ball_and_tubes())


def test_draw_line_is_one_voxel_thick():
    vol = synthetic.draw_line(np.zeros((20, 20, 20), dtype=np.uint8), (1, 2, 3), (15, 9, 4))
    assert vol.sum() == 15  # one voxel per step along the longest axis
    assert skeleton.SkeletonAnalyzer(vol).summary() == {1: 2, 2: 13}


def test_tree_skeleton():
    sa = skeleton.SkeletonAnalyzer(synthetic.tree_skeleton())
    assert len(sa.end_points) == 4
    assert sa.voxel_count == 86


def test_helix():
    pts = synthetic.helix(n=21, radius=5, pitch=4, turns=1)
    assert pts.shape == (21, 3)
    np.testing.assert_allclose(np.hypot(pts[:, 0], pts[:, 1]), 5)
    np.testing.assert_allclose(pts[[0, -1]], [(5, 0, 0), (5, 0, 4)], atol=1e-12)
