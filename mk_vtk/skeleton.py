"""
Analysis of binary 3D objects and their skeletons (e.g. vessel centrelines),
using numpy only.

- ``neighbour_count``: number of 26-connected neighbours of every object voxel.
- ``SkeletonAnalyzer``: classifies skeleton voxels into end points, branch
  voxels and bifurcations by their neighbour count.
- ``boundary_mask``: object voxels that touch the background through a face
  (the outer layer of an object), as opposed to inner voxels.

Arrays use (x, y, z) axis order, as in ``image.to_numpy``.

(C) MK & AM

Created: 2019.06.28
Updated: 2026.12.07
"""

import itertools

import numpy as np

__all__ = ["neighbour_count", "boundary_mask", "SkeletonAnalyzer"]

_OFFSETS_26 = [d for d in itertools.product((-1, 0, 1), repeat=3) if d != (0, 0, 0)]
_OFFSETS_6 = [d for d in _OFFSETS_26 if sum(map(abs, d)) == 1]


def _as_mask(data):
    mask = np.asarray(data) > 0
    if mask.ndim != 3:
        raise ValueError(f"expected a 3D array, got shape {mask.shape}")
    return mask


def _shifted(padded, offset):
    """View of the padded array moved by ``offset``, cropped to the original shape."""
    sl = tuple(slice(1 + d, padded.shape[i] - 1 + d) for i, d in enumerate(offset))
    return padded[sl]


def neighbour_count(data):
    """
    For every object voxel (value > 0): how many of its 26 neighbours belong to
    the object. Background voxels get 0. Returns an int array of the input shape.
    """
    mask = _as_mask(data)
    padded = np.pad(mask, 1)
    count = np.zeros(mask.shape, dtype=np.int8)
    for offset in _OFFSETS_26:
        count += _shifted(padded, offset)
    return np.where(mask, count, 0)


def boundary_mask(data):
    """
    Object voxels with at least one of their 6 face neighbours in the background.
    ``data & ~boundary_mask(data)`` gives the inner voxels.
    """
    mask = _as_mask(data)
    padded = np.pad(mask, 1)
    inner = mask.copy()
    for offset in _OFFSETS_6:
        inner &= _shifted(padded, offset)
    return mask & ~inner


class SkeletonAnalyzer:
    """
    Characteristic points of a one-voxel-thick 3D skeleton (26-connectivity).

    Attributes (voxel indices as (N, 3) arrays):
        ``isolated``     - voxels without neighbours,
        ``end_points``   - voxels with 1 neighbour (branch ends),
        ``branch_voxels``- voxels with 2 neighbours (inside a branch),
        ``bifurcations`` - voxels with 3 or more neighbours.
    ``by_count[n]`` gives the voxels with exactly ``n`` neighbours.
    """

    def __init__(self, skeleton):
        self.mask = _as_mask(skeleton)
        self.neighbours = neighbour_count(self.mask)
        counts = self.neighbours[self.mask]
        coords = np.argwhere(self.mask)
        self.by_count = {int(n): coords[counts == n] for n in np.unique(counts)}

    def _with(self, n):
        return self.by_count.get(n, np.empty((0, 3), dtype=np.intp))

    @property
    def voxel_count(self):
        return int(self.mask.sum())

    @property
    def isolated(self):
        return self._with(0)

    @property
    def end_points(self):
        return self._with(1)

    @property
    def branch_voxels(self):
        return self._with(2)

    @property
    def bifurcations(self):
        coords = [v for n, v in self.by_count.items() if n >= 3]
        return np.concatenate(coords) if coords else self._with(3)

    def summary(self):
        """Number of voxels for each neighbour count, e.g. ``{1: 3, 2: 8, 3: 1}``."""
        return {n: len(v) for n, v in sorted(self.by_count.items())}

    def __repr__(self):
        return f"SkeletonAnalyzer(voxels={self.voxel_count}, neighbours->voxels={self.summary()})"
