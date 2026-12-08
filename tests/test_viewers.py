"""
Tests for mk_vtk.viewers with the non-interactive Agg backend (no window).

Created: 2026.12.07
Updated: 2026.12.08
"""

from types import SimpleNamespace

import numpy as np
import pytest

matplotlib = pytest.importorskip("matplotlib")
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from mk_vtk import viewers  # noqa: E402


@pytest.fixture
def volume():
    vol = np.zeros((10, 8, 6), dtype=np.uint8)
    vol[2, 3, 4] = 200  # one bright voxel
    return vol


@pytest.fixture(autouse=True)
def close_figures():
    yield
    plt.close("all")


def test_mip_projections(volume):
    fig = viewers.mip(volume, title="test")
    images = [ax.get_images()[0].get_array() for ax in fig.axes]
    assert [im.shape for im in images] == [(6, 8), (6, 10), (8, 10)]  # (rows, cols) = (j, i)
    assert images[0][4, 3] == 200  # along x: (y=3, z=4)
    assert images[1][4, 2] == 200  # along y: (x=2, z=4)
    assert images[2][3, 2] == 200  # along z: (x=2, y=3)


def test_slice_viewer_navigation(volume):
    v = viewers.SliceViewer(volume, axis="z")
    assert v.index == 3
    v.set_index(4)
    assert v.image.get_array()[3, 2] == 200
    assert v.slider.val == 4
    v.on_scroll(SimpleNamespace(button="up"))
    assert v.index == 5
    v.on_scroll(SimpleNamespace(button="up"))
    assert v.index == 5  # clipped at the last slice
    v.slider.set_val(0)
    assert v.index == 0


def test_slice_viewer_axis_x(volume):
    v = viewers.SliceViewer(volume, axis=0)
    v.set_index(2)
    assert v.image.get_array().shape == (6, 8)
    assert v.image.get_array()[4, 3] == 200


def test_slice_viewer_axis_names(volume):
    assert viewers.SliceViewer(volume, axis="Z").axis == 2
    assert viewers.SliceViewer(volume, axis="y").axis == 1
    for bad in ("", "xy", "w", 3, -1):
        with pytest.raises(ValueError, match="axis must be"):
            viewers.SliceViewer(volume, axis=bad)


def test_rejects_2d():
    with pytest.raises(ValueError):
        viewers.mip(np.zeros((3, 3)))
