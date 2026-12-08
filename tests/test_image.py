"""
Tests for mk_vtk.image on small synthetic volumes.

Created: 2026.12.07
Updated: 2026.12.08
"""

import numpy as np
import pytest

from mk_vtk import image


@pytest.fixture
def volume():
    """Non-cubic volume with distinct values, so axis-order mistakes show up."""
    return np.arange(4 * 5 * 6, dtype=np.int16).reshape(4, 5, 6)


def test_numpy_roundtrip_keeps_values_shape_and_dtype(volume):
    img = image.from_numpy(volume, spacing=(0.5, 1.0, 2.0), origin=(1, 2, 3))
    assert img.GetDimensions() == (4, 5, 6)
    assert img.GetSpacing() == (0.5, 1.0, 2.0)
    assert img.GetOrigin() == (1.0, 2.0, 3.0)
    out = image.to_numpy(img)
    assert out.dtype == volume.dtype
    np.testing.assert_array_equal(out, volume)


def test_voxel_index_matches_vtk_point(volume):
    img = image.from_numpy(volume)
    assert img.GetScalarComponentAsDouble(3, 1, 2, 0) == volume[3, 1, 2]


def test_from_numpy_bool_mask_becomes_uint8(volume):
    mask = volume > 50
    out = image.to_numpy(image.from_numpy(mask))
    assert out.dtype == np.uint8
    np.testing.assert_array_equal(out, mask.astype(np.uint8))


def test_to_numpy_rgb_image():
    from vtkmodules.util.numpy_support import numpy_to_vtk
    from vtkmodules.vtkCommonDataModel import vtkImageData

    rgb = np.arange(4 * 5 * 6 * 3, dtype=np.uint8).reshape(4, 5, 6, 3)
    img = vtkImageData()
    img.SetDimensions(4, 5, 6)
    flat = rgb.reshape(-1, 3, order="F")  # x fastest, one row (R, G, B) per voxel
    img.GetPointData().SetScalars(numpy_to_vtk(flat, deep=True))
    assert img.GetScalarComponentAsDouble(3, 1, 2, 2) == rgb[3, 1, 2, 2]
    np.testing.assert_array_equal(image.to_numpy(img), rgb)


def test_to_numpy_rejects_image_without_scalars():
    from vtkmodules.vtkCommonDataModel import vtkImageData

    img = vtkImageData()
    img.SetDimensions(2, 2, 2)
    with pytest.raises(ValueError, match="no scalars"):
        image.to_numpy(img)


def test_from_numpy_rejects_2d():
    with pytest.raises(ValueError):
        image.from_numpy(np.zeros((3, 3)))


def test_nifti_roundtrip(tmp_path, volume):
    path = tmp_path / "vol.nii.gz"
    image.write_nifti(image.from_numpy(volume, spacing=(0.5, 1.0, 2.0)), path)
    img, reader = image.read_nifti(path, with_reader=True)
    np.testing.assert_array_equal(image.to_numpy(img), volume)
    assert img.GetSpacing() == pytest.approx((0.5, 1.0, 2.0))

    copy_path = tmp_path / "copy.nii.gz"
    image.write_nifti(img, copy_path, header_from=reader)
    copy, copy_reader = image.read_nifti(copy_path, with_reader=True)
    np.testing.assert_array_equal(image.to_numpy(copy), volume)
    assert copy_reader.GetNIFTIHeader().GetDim(0) == 3  # still 3D, no time axis added


def test_vtk_legacy_roundtrip(tmp_path, volume):
    path = tmp_path / "vol.vtk"
    image.write_vtk(image.from_numpy(volume), path)
    np.testing.assert_array_equal(image.to_numpy(image.read_vtk(path)), volume)


@pytest.mark.parametrize("compress", [True, False])
def test_vti_roundtrip(tmp_path, volume, compress):
    path = tmp_path / "vol.vti"
    image.write_vti(image.from_numpy(volume, spacing=(0.5, 1.0, 2.0), origin=(1, 2, 3)),
                    path, compress=compress)
    img = image.read_vti(path)
    np.testing.assert_array_equal(image.to_numpy(img), volume)
    assert img.GetSpacing() == (0.5, 1.0, 2.0)
    assert img.GetOrigin() == (1.0, 2.0, 3.0)


def test_raw_read(tmp_path):
    vol = np.random.default_rng(0).integers(0, 255, size=(4, 5, 6), dtype=np.uint8)
    path = tmp_path / "vol.raw"
    vol.ravel(order="F").tofile(path)
    img = image.read_raw(path, extent=(0, 3, 0, 4, 0, 5))
    np.testing.assert_array_equal(image.to_numpy(img), vol)


def test_extract_voi(volume):
    voi = image.extract_voi(image.from_numpy(volume), region=(1, 2, 0, 3, 2, 5))
    np.testing.assert_array_equal(image.to_numpy(voi), volume[1:3, 0:4, 2:6])


@pytest.mark.parametrize("method", ["nearest", "linear", "cubic"])
def test_resample_changes_spacing_and_size(volume, method):
    out = image.resample(image.from_numpy(volume.astype(np.float32)), (2.0, 2.0, 2.0), method)
    assert out.GetSpacing() == (2.0, 2.0, 2.0)
    assert out.GetOrigin() == (0.0, 0.0, 0.0)
    assert all(n_out < n_in for n_out, n_in in zip(out.GetDimensions(), volume.shape))


def test_resample_rejects_unknown_method(volume):
    with pytest.raises(ValueError):
        image.resample(image.from_numpy(volume), method="spline")


def test_threshold_upper(volume):
    out = image.to_numpy(image.threshold_upper(image.from_numpy(volume), lower=60, in_value=1))
    np.testing.assert_array_equal(out, (volume >= 60).astype(volume.dtype))


def test_gradient_magnitude_of_linear_ramp_uses_spacing():
    # intensity = 3 * x (voxels); with spacing 0.5 mm the gradient is 6 per mm
    ramp = np.broadcast_to(3.0 * np.arange(8)[:, None, None], (8, 5, 4)).astype(np.float32)
    img = image.from_numpy(ramp, spacing=(0.5, 1.0, 1.0))
    out = image.to_numpy(image.gradient_magnitude(img, sigma=0))
    assert out.dtype == np.float32
    np.testing.assert_allclose(out[1:-1], 6.0, rtol=1e-5)


def test_gradient_magnitude_is_largest_at_the_edge():
    step = np.zeros((20, 6, 6), dtype=np.int16)
    step[10:] = 100
    out = image.to_numpy(image.gradient_magnitude(image.from_numpy(step), sigma=1.0))
    profile = out[:, 3, 3]
    assert profile.argmax() in (9, 10)
    assert profile[0] < 1e-3 and profile[-1] < 1e-3
