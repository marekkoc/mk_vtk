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


def _is_chain(branch):
    """Consecutive voxels are 26-neighbours and no voxel repeats."""
    steps = np.abs(np.diff(branch, axis=0))
    return bool(np.all(steps.max(axis=1) == 1)) and len(_as_set(branch)) == len(branch)


def test_split_branches_y(y_skeleton):
    branches = skeleton.split_branches(y_skeleton)
    assert [len(b) for b in branches] == [4, 2, 2, 1]  # stem, two arms, isolated voxel
    stem = branches[0]
    assert {tuple(stem[0]), tuple(stem[-1])} == {(2, 5, 5), (5, 5, 5)}
    assert all(_is_chain(b) for b in branches)
    found = set().union(*(_as_set(b) for b in branches))
    assert found == _as_set(np.argwhere(y_skeleton)) - {(6, 5, 5)}  # all but the bifurcation


def test_split_branches_loop():
    sk = np.zeros((6, 6, 3), dtype=np.uint8)
    for p in [(1, 1), (1, 2), (1, 3), (2, 4), (3, 4), (4, 3), (4, 2), (4, 1), (3, 0), (2, 0)]:
        sk[p[0], p[1], 1] = 1
    branches = skeleton.split_branches(sk)
    assert len(branches) == 1 and len(branches[0]) == 10
    assert _is_chain(branches[0])


def test_split_branches_synthetic_tree():
    from mk_vtk import synthetic
    tree = synthetic.tree_skeleton()
    sa = skeleton.SkeletonAnalyzer(tree)
    branches = skeleton.split_branches(tree)
    assert all(_is_chain(b) for b in branches)
    assert sum(len(b) for b in branches) + len(sa.bifurcations) == sa.voxel_count
    ends = _as_set(sa.end_points)
    assert ends <= {tuple(b[0]) for b in branches} | {tuple(b[-1]) for b in branches}


def test_split_branches_empty():
    assert skeleton.split_branches(np.zeros((3, 3, 3))) == []
