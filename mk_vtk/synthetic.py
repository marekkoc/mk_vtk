"""
Small synthetic 3D data for examples and tests (numpy arrays, (x, y, z) axis order).

- ``ball_and_tubes``: a grey-level volume with a ball and two straight "vessels"
  on a noisy background.
- ``draw_line``: a one-voxel-thick, 26-connected line in a volume.
- ``tree_skeleton``: a one-voxel-thick vessel tree (trunk and branches).
- ``helix``: points of a helix, a smooth 3D curve like a vessel centreline.

Created: 2026.12.07
Updated: 2026.12.07
"""

import numpy as np

__all__ = ["ball_and_tubes", "draw_line", "tree_skeleton", "helix", "TREE_SEGMENTS"]


def ball_and_tubes(shape=(80, 80, 40), spacing=(0.5, 0.5, 1.0), value=200,
                   background=30, noise=10, seed=0):
    """
    uint8 volume: a ball (radius 7.5 mm) in the middle, a tube along x
    (radius 2 mm) through it and a diagonal tube (radius 1.5 mm) above it, all
    set to ``value``, on a Gaussian-noise background. Sizes are in millimetres,
    so the shapes stay round for any ``spacing``; the defaults fit ``shape``.
    """
    x, y, z = (a * s for a, s in zip(np.indices(shape), spacing))
    cx, cy, cz = (n * s / 2 for n, s in zip(shape, spacing))
    ball = (x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2 < 7.5 ** 2
    tube_x = (y - cy) ** 2 + (z - cz) ** 2 < 2.0 ** 2
    tube_d = ((x - y) / np.sqrt(2)) ** 2 + (z - cz - 10) ** 2 < 1.5 ** 2
    rng = np.random.default_rng(seed)
    vol = rng.normal(background, noise, size=shape)
    vol[ball | tube_x | tube_d] = value
    return np.clip(vol, 0, 255).astype(np.uint8)


def draw_line(volume, start, end, value=1):
    """Set a 26-connected, one-voxel-thick line from ``start`` to ``end`` (inclusive)."""
    start, end = np.asarray(start), np.asarray(end)
    steps = int(np.abs(end - start).max())
    points = np.rint(np.linspace(start, end, steps + 1)).astype(int)
    volume[tuple(points.T)] = value
    return volume


# Segments of ``tree_skeleton`` as (start, end) voxel indices.
TREE_SEGMENTS = [
    ((5, 30, 15), (25, 30, 15)),    # trunk
    ((25, 30, 15), (40, 18, 15)),   # branch 1
    ((40, 18, 15), (55, 10, 12)),   # branch 1, continued
    ((40, 18, 15), (50, 22, 30)),   # sub-branch of branch 1
    ((25, 30, 15), (45, 45, 22)),   # branch 2
]


def tree_skeleton(shape=(60, 60, 35), segments=TREE_SEGMENTS):
    """uint8 volume with a one-voxel-thick tree: 4 end points and 2 bifurcations."""
    volume = np.zeros(shape, dtype=np.uint8)
    for start, end in segments:
        draw_line(volume, start, end)
    return volume


def helix(n=40, radius=10.0, pitch=8.0, turns=2.0):
    """
    (n, 3) points of a helix around the z axis, starting at (radius, 0, 0);
    ``pitch`` is the rise per turn (same units as ``radius``).
    """
    if n < 2:
        raise ValueError(f"need at least 2 points, got {n}")
    t = np.linspace(0.0, 2 * np.pi * turns, n)
    return np.column_stack((radius * np.cos(t), radius * np.sin(t), pitch * t / (2 * np.pi)))
