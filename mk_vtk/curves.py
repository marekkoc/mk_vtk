"""
Helpers for 3D curves given as (N, 3) point arrays (e.g. vessel centrelines).

Based on: examples/legacy/test_TangentVersors-frame.py

Created: 2019.07.31
Updated: 2026.12.08
"""

import numpy as np

__all__ = ["smooth", "tangents"]


def smooth(coords, window=5):
    """
    Moving average of the curve ``coords`` (N, 3) over ``window`` points (odd, >= 1),
    e.g. to turn a staircase of skeleton voxels into a smooth centreline.
    Near the ends the window shrinks symmetrically, so the first and last points
    stay where they are. Returns a float (N, 3) array.
    """
    coords = np.asarray(coords, dtype=float)
    if coords.ndim != 2 or coords.shape[1] != 3:
        raise ValueError(f"expected an (N, 3) array, got shape {coords.shape}")
    if window < 1 or window % 2 == 0:
        raise ValueError(f"window must be an odd number >= 1, got {window}")
    n = len(coords)
    i = np.arange(n)
    half = np.minimum(np.minimum(i, n - 1 - i), window // 2)
    csum = np.vstack([np.zeros((1, 3)), np.cumsum(coords, axis=0)])
    return (csum[i + half + 1] - csum[i - half]) / (2 * half + 1)[:, None]


def tangents(coords):
    """
    Unit tangent vectors (N, 3) of the curve through ``coords`` (N, 3), N >= 2:
    central differences inside, one-sided differences at both ends.
    Raises ``ValueError`` if two consecutive points are equal, or if the curve
    turns back on itself (``coords[i - 1] == coords[i + 1]``): the tangent is undefined there.
    """
    coords = np.asarray(coords, dtype=float)
    if coords.ndim != 2 or coords.shape[1] != 3 or len(coords) < 2:
        raise ValueError(f"expected an (N, 3) array with N >= 2, got shape {coords.shape}")
    step = np.linalg.norm(np.diff(coords, axis=0), axis=1)
    if np.any(step == 0):
        i = int(np.flatnonzero(step == 0)[0])
        raise ValueError(f"repeated consecutive points at index {i}")
    d = np.gradient(coords, axis=0)
    norm = np.linalg.norm(d, axis=1, keepdims=True)
    if np.any(norm == 0):
        i = int(np.flatnonzero(norm[:, 0] == 0)[0])
        raise ValueError(f"the curve turns back on itself at point {i} (tangent undefined)")
    return d / norm
