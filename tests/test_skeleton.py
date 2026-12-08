"""
Tests for mk_vtk.skeleton on small synthetic skeletons and blocks.

Created: 2026.12.07
Updated: 2026.12.08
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


def _skeleton_of(points, shape=(10, 10, 10)):
    sk = np.zeros(shape, dtype=np.uint8)
    for p in points:
        sk[p] = 1
    return sk


STAIRS_2D = [(1, 1, 5), (2, 1, 5), (2, 2, 5), (3, 2, 5), (3, 3, 5), (4, 3, 5), (5, 3, 5)]
STAIRS_3D = [(1, 1, 1), (2, 1, 1), (2, 2, 1), (2, 2, 2), (3, 2, 2), (3, 3, 2), (3, 3, 3)]


def test_branch_count_matches_neighbour_count_on_thin_skeleton(y_skeleton):
    np.testing.assert_array_equal(skeleton.branch_count(y_skeleton),
                                  skeleton.neighbour_count(y_skeleton))


@pytest.mark.parametrize("points", [STAIRS_2D, STAIRS_3D], ids=["2d", "3d"])
def test_staircase_is_one_branch(points):
    sk = _skeleton_of(points)
    assert skeleton.neighbour_count(sk).max() >= 3  # steps touch 3+ voxels...
    sa = skeleton.SkeletonAnalyzer(sk)
    assert sa.bifurcations.shape == (0, 3)  # ...but are not bifurcations
    assert _as_set(sa.end_points) == {points[0], points[-1]}
    branches = skeleton.split_branches(sk)
    assert len(branches) == 1
    walked = [tuple(int(c) for c in p) for p in branches[0]]
    assert walked in (points, points[::-1])  # every step, in order


def test_y_with_staircase_arm():
    stem = [(x, 5, 5) for x in range(2, 7)]
    arm_up = [(7, 6, 5), (7, 7, 5), (8, 7, 5), (8, 8, 5)]  # with steps
    arm_down = [(7, 4, 5), (8, 3, 5)]
    sk = _skeleton_of(stem + arm_up + arm_down)
    sa = skeleton.SkeletonAnalyzer(sk)
    assert _as_set(sa.bifurcations) == {(6, 5, 5)}
    assert _as_set(sa.end_points) == {(2, 5, 5), (8, 8, 5), (8, 3, 5)}
    branches = skeleton.split_branches(sk)
    assert [len(b) for b in branches] == [4, 4, 2]
    assert all(_is_chain(b) for b in branches)
    assert _branch_sets(branches) == _branch_sets([stem[:-1], arm_up, arm_down])


def _branch_sets(branches):
    return {frozenset(_as_set(b)) for b in branches}


def test_t_junction():
    trunk_left = [(x, 5, 5) for x in range(1, 5)]
    trunk_right = [(x, 5, 5) for x in range(6, 9)]
    arm = [(5, y, 5) for y in range(6, 9)]
    sk = _skeleton_of(trunk_left + [(5, 5, 5)] + trunk_right + arm)
    sa = skeleton.SkeletonAnalyzer(sk)
    assert _as_set(sa.bifurcations) == {(5, 5, 5)}
    assert _as_set(sa.end_points) == {(1, 5, 5), (8, 5, 5), (5, 8, 5)}
    branches = skeleton.split_branches(sk)
    assert all(_is_chain(b) for b in branches)
    # voxels next to the bifurcation touch diagonally, but the branches stay separate
    assert _branch_sets(branches) == _branch_sets([trunk_left, trunk_right, arm])


def test_cross_junction_with_2x2_core():
    core = [(5, 5, 5), (5, 6, 5), (6, 5, 5), (6, 6, 5)]
    arms = [[(4, 4, 5), (3, 3, 5)], [(7, 7, 5), (8, 8, 5)],
            [(4, 7, 5), (3, 8, 5)], [(7, 4, 5), (8, 3, 5)]]
    sk = _skeleton_of(core + [p for arm in arms for p in arm])
    sa = skeleton.SkeletonAnalyzer(sk)
    assert _as_set(sa.bifurcations) == set(core)
    assert _as_set(sa.end_points) == {arm[-1] for arm in arms}
    branches = skeleton.split_branches(sk)
    assert _branch_sets(branches) == _branch_sets(arms)


def test_2x2_loop():
    square = [(5, 5, 5), (5, 6, 5), (6, 6, 5), (6, 5, 5)]
    sk = _skeleton_of(square)
    sa = skeleton.SkeletonAnalyzer(sk)
    assert sa.summary() == {2: 4}  # no ends, no bifurcations
    branches = skeleton.split_branches(sk)
    assert len(branches) == 1 and _as_set(branches[0]) == set(square)
    assert _is_chain(branches[0])
    assert np.abs(branches[0][0] - branches[0][-1]).max() == 1  # closed
