"""
Helpers for 3D curves given as (N, 3) point arrays (e.g. vessel centrelines).

Based on: examples/legacy/test_TangentVersors-frame.py

Created: 2019.07.31
Updated: 2026.12.07
"""

import numpy as np

__all__ = ["tangents"]


def tangents(coords):
    """
    Unit tangent vectors (N, 3) of the curve through ``coords`` (N, 3), N >= 2:
    central differences inside, one-sided differences at both ends.
    """
    coords = np.asarray(coords, dtype=float)
    if coords.ndim != 2 or coords.shape[1] != 3 or len(coords) < 2:
        raise ValueError(f"expected an (N, 3) array with N >= 2, got shape {coords.shape}")
    d = np.gradient(coords, axis=0)
    norm = np.linalg.norm(d, axis=1, keepdims=True)
    if np.any(norm == 0):
        raise ValueError("the curve has repeated consecutive points")
    return d / norm
