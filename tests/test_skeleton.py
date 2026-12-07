"""
Tests for mk_vtk.skeleton on small synthetic skeletons and blocks.

Created: 2026.12.07
Updated: 2026.12.07
"""

import numpy as np
import pytest

from mk_vtk import skeleton


@pytest.fixture
def y_skeleton():
    """A 'Y': stem along x, two diagonal branches from the bifurcation at (6, 5, 5)."""
    sk = np.zeros((10, 10, 10), dtype=np.uint8)
    for x in range(2, 7):
        sk[x, 5, 5] = 1
    for p in [(7, 6, 5), (8, 7, 5), (7, 4, 5), (8, 3, 5)]:
        sk[p] = 1
    sk[0, 0, 9] = 1  # an isolated voxel
    return sk


def _as_set(coords):
    return {tuple(int(c) for c in p) for p in coords}


def test_neighbour_count(y_skeleton):
    n = skeleton.neighbour_count(y_skeleton)
    assert n[2, 5, 5] == 1
    assert n[4, 5, 5] == 2
    assert n[6, 5, 5] == 3
    assert n[0, 0, 9] == 0
    assert n[0, 0, 0] == 0  # background


def test_skeleton_analyzer(y_skeleton):
    sa = skeleton.SkeletonAnalyzer(y_skeleton)
    assert sa.voxel_count == 10
    assert _as_set(sa.end_points) == {(2, 5, 5), (8, 7, 5), (8, 3, 5)}
    assert _as_set(sa.bifurcations) == {(6, 5, 5)}
    assert _as_set(sa.isolated) == {(0, 0, 9)}
    assert len(sa.branch_voxels) == 5
    assert sa.summary() == {0: 1, 1: 3, 2: 5, 3: 1}
    assert "voxels=10" in repr(sa)


def test_skeleton_analyzer_without_bifurcations():
    sk = np.zeros((5, 5, 5))
    sk[1:4, 2, 2] = 1
    sa = skeleton.SkeletonAnalyzer(sk)
    assert sa.bifurcations.shape == (0, 3)
    assert len(sa.end_points) == 2


def test_boundary_mask_of_a_block():
    block = np.zeros((5, 5, 5), dtype=bool)
    block[1:4, 1:4, 1:4] = True
    outer = skeleton.boundary_mask(block)
    assert outer.sum() == 26
    assert _as_set(np.argwhere(block & ~outer)) == {(2, 2, 2)}


def test_boundary_mask_at_array_edge():
    full = np.ones((3, 3, 3))
    assert skeleton.boundary_mask(full).sum() == 26  # outside the array is background


def test_rejects_2d():
    with pytest.raises(ValueError):
        skeleton.neighbour_count(np.ones((3, 3)))
