"""
Tests for mk_vtk.curves.

Created: 2026.12.07
Updated: 2026.12.08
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


def test_tangents_repeated_point_inside():
    with pytest.raises(ValueError, match="repeated consecutive points at index 1"):
        curves.tangents([(0, 0, 0), (1, 0, 0), (1, 0, 0), (2, 0, 0)])


def test_tangents_curve_turning_back():
    with pytest.raises(ValueError, match="turns back on itself at point 2"):
        curves.tangents([(0, 0, 0), (1, 0, 0), (2, 0, 0), (1, 0, 0), (0, 0, 0)])


def test_tangents_right_angle_is_fine():
    t = curves.tangents([(0, 0, 0), (1, 0, 0), (1, 1, 0)])
    np.testing.assert_allclose(t[1], np.array([1, 1, 0]) / np.sqrt(2))


def test_smooth_keeps_a_line_and_its_ends():
    line = np.column_stack([np.arange(10.0), 2 * np.arange(10.0), np.zeros(10)])
    np.testing.assert_allclose(curves.smooth(line, window=5), line)


def test_smooth_staircase():
    stairs = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (2, 1, 0), (2, 2, 0)]
    s = curves.smooth(stairs, window=3)
    np.testing.assert_allclose(s[[0, -1]], [(0, 0, 0), (2, 2, 0)])     # ends fixed
    np.testing.assert_allclose(s[2], [4 / 3, 2 / 3, 0])                 # mean of points 1-3
    assert curves.tangents(s).shape == (5, 3)


def test_smooth_window_1_and_bad_input():
    pts = np.random.default_rng(0).random((6, 3))
    np.testing.assert_allclose(curves.smooth(pts, window=1), pts)
    with pytest.raises(ValueError):
        curves.smooth(pts, window=4)
    with pytest.raises(ValueError):
        curves.smooth([(0, 0)], window=3)
