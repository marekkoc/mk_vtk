"""
Tests for mk_vtk.labeling on a small synthetic volume with three objects.

Created: 2026.12.07
Updated: 2026.12.07
"""

import numpy as np
import pytest

pytest.importorskip("scipy")

from mk_vtk import labeling  # noqa: E402


@pytest.fixture
def objects():
    """Objects of 1, 8 and 27 voxels, plus two voxels touching only by a corner."""
    vol = np.zeros((12, 12, 12), dtype=np.uint8)
    vol[0, 0, 0] = 1                 # 1 voxel
    vol[3:5, 3:5, 3:5] = 1           # 8 voxels
    vol[7:10, 7:10, 7:10] = 1        # 27 voxels
    vol[0, 11, 11] = vol[1, 10, 10] = 1  # corner neighbours
    return vol


def test_label_connectivity(objects):
    assert labeling.label(objects, connectivity=3)[1] == 4
    assert labeling.label(objects, connectivity=1)[1] == 5  # corner pair split


def test_object_sizes(objects):
    labels, _ = labeling.label(objects)
    assert sorted(labeling.object_sizes(labels)[1:]) == [1, 2, 8, 27]


def test_relabel_by_size(objects):
    ranked = labeling.relabel_by_size(labeling.label(objects)[0])
    assert ranked[8, 8, 8] == 1
    assert ranked[3, 3, 3] == 2
    assert ranked[0, 11, 11] == 3
    assert ranked[0, 0, 0] == 4
    assert ranked[11, 0, 0] == 0


def test_keep_largest(objects):
    two = labeling.keep_largest(objects, n=2)
    assert two.dtype == bool
    assert two.sum() == 27 + 8


def test_remove_small(objects):
    assert labeling.remove_small(objects, min_voxels=2).sum() == 27 + 8 + 2
    assert labeling.remove_small(objects, min_voxels=9).sum() == 27


def test_empty_volume():
    empty = np.zeros((3, 3, 3))
    assert labeling.label(empty)[1] == 0
    assert labeling.keep_largest(empty).sum() == 0
    assert labeling.remove_small(empty, 1).sum() == 0
