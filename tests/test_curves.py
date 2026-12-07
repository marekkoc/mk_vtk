"""
Tests for mk_vtk.curves.

Created: 2026.12.07
Updated: 2026.12.07
"""

import numpy as np
import pytest

from mk_vtk import curves, synthetic


def test_tangents_of_a_line():
    t = curves.tangents([(0, 0, 0), (1, 1, 0), (2, 2, 0)])
    np.testing.assert_allclose(t, np.tile([1, 1, 0], (3, 1)) / np.sqrt(2))


def test_tangents_of_a_helix_are_unit_and_perpendicular_to_the_radius():
    pts = synthetic.helix(n=200, radius=10, pitch=8, turns=2)
    t = curves.tangents(pts)
    np.testing.assert_allclose(np.linalg.norm(t, axis=1), 1)
    radial = pts[:, :2] / 10
    assert np.abs(np.sum(t[1:-1, :2] * radial[1:-1], axis=1)).max() < 1e-3


def test_tangents_bad_input():
    with pytest.raises(ValueError):
        curves.tangents([(0, 0, 0)])
    with pytest.raises(ValueError):
        curves.tangents([(0, 0, 0), (0, 0, 0)])
