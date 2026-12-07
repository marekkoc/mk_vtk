"""
Tests for mk_vtk.io_numpy on small synthetic files.

Created: 2026.12.07
Updated: 2026.12.07
"""

import numpy as np
import pytest

from mk_vtk import image, io_numpy


@pytest.fixture
def volume():
    return np.arange(4 * 5 * 6, dtype=np.int16).reshape(4, 5, 6)


def test_nifti_roundtrip_with_spacing(tmp_path, volume):
    pytest.importorskip("nibabel")
    path = tmp_path / "vol.nii.gz"
    io_numpy.save_nifti(volume, path, spacing=(0.5, 1.0, 2.0))
    data, affine = io_numpy.load(path, with_affine=True)
    assert data.dtype == volume.dtype
    np.testing.assert_array_equal(data, volume)
    np.testing.assert_array_equal(np.diag(affine), (0.5, 1.0, 2.0, 1.0))


def test_nifti_header_from_and_bool(tmp_path, volume):
    nib = pytest.importorskip("nibabel")
    ref = tmp_path / "ref.nii"
    affine = np.diag([2.0, 2.0, 3.0, 1.0])
    affine[:3, 3] = (10, 20, 30)
    io_numpy.save_nifti(volume, ref, affine=affine)
    out = tmp_path / "mask.nii.gz"
    io_numpy.save_nifti(volume > 50, out, header_from=ref)
    img = nib.load(out)
    np.testing.assert_array_equal(img.affine, affine)
    assert img.get_data_dtype() == np.uint8
    np.testing.assert_array_equal(io_numpy.load(out), (volume > 50).astype(np.uint8))


def test_nifti_matches_vtk_reader(tmp_path, volume):
    pytest.importorskip("nibabel")
    path = tmp_path / "vol.nii.gz"
    io_numpy.save_nifti(volume, path)
    np.testing.assert_array_equal(image.to_numpy(image.read_nifti(path)), volume)


def test_npy(tmp_path, volume):
    path = tmp_path / "vol.npy"
    np.save(path, volume)
    np.testing.assert_array_equal(io_numpy.load(path), volume)


def test_raw_orders_match_vtk_reader(tmp_path):
    vol = np.random.default_rng(0).integers(0, 255, size=(4, 5, 6), dtype=np.uint8)
    path = tmp_path / "vol.raw"
    vol.ravel(order="F").tofile(path)
    np.testing.assert_array_equal(io_numpy.load(path, dtype=np.uint8, shape=vol.shape), vol)
    np.testing.assert_array_equal(
        image.to_numpy(image.read_raw(path, extent=(0, 3, 0, 4, 0, 5))), vol)
    c_path = tmp_path / "c.raw"
    vol.tofile(c_path)
    np.testing.assert_array_equal(
        io_numpy.load(c_path, dtype=np.uint8, shape=vol.shape, order="C"), vol)
    with pytest.raises(ValueError):
        io_numpy.load(path)


def test_mat(tmp_path, volume):
    sio = pytest.importorskip("scipy.io")
    one = tmp_path / "one.mat"
    sio.savemat(one, {"img": volume})
    np.testing.assert_array_equal(io_numpy.load(one), volume)
    two = tmp_path / "two.mat"
    sio.savemat(two, {"a": volume, "b": volume + 1})
    np.testing.assert_array_equal(io_numpy.load(two, key="b"), volume + 1)
    with pytest.raises(ValueError, match="'a', 'b'"):
        io_numpy.load(two)


def test_ves(tmp_path):
    path = tmp_path / "tree.ves"
    path.write_text("x y z r\n0 0 0 1.5\n1 0 0 1.25\n")
    np.testing.assert_array_equal(io_numpy.load(path), [[0, 0, 0, 1.5], [1, 0, 0, 1.25]])


def test_unsupported(tmp_path):
    with pytest.raises(ValueError):
        io_numpy.load(tmp_path / "a.png")
    with pytest.raises(ValueError):
        io_numpy.load(tmp_path / "a.npy", with_affine=True)
