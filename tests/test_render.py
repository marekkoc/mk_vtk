"""
Tests for mk_vtk.render: offscreen rendering to PNG, no window is opened.

Created: 2026.12.07
Updated: 2026.12.08
"""

import numpy as np
import pytest
from vtkmodules.util.numpy_support import vtk_to_numpy
from vtkmodules.vtkIOImage import vtkPNGReader

from mk_vtk import image, polydata, render, sources


def _read_png(path):
    """PNG as an (rows, columns, channels) array; row 0 is the bottom of the image."""
    reader = vtkPNGReader()
    reader.SetFileName(str(path))
    reader.Update()
    img = reader.GetOutput()
    nx, ny, _ = img.GetDimensions()
    return vtk_to_numpy(img.GetPointData().GetScalars()).reshape(ny, nx, -1)


@pytest.fixture
def renderer():
    r = render.Renderer(size=(200, 150), background=(0, 0, 0), offscreen=True)
    yield r
    r.close()


def test_screenshot_shows_red_cube(renderer, tmp_path):
    renderer.add(render.actor(sources.cube(), color=(1, 0, 0)))
    renderer.reset_camera()
    path = renderer.screenshot(tmp_path / "cube")
    assert path.suffix == ".png"
    rgb = _read_png(path)
    assert rgb.shape == (150, 200, 3)
    assert rgb[75, 100, 0] > 100 and rgb[75, 100, 1] < 50  # red in the middle
    assert rgb[0, 0].sum() == 0  # black background in the corner


def test_screenshot_keeps_dots_in_name(renderer, tmp_path):
    renderer.add(sources.sphere())
    assert renderer.screenshot(tmp_path / "case_1.5mm").name == "case_1.5mm.png"
    assert renderer.screenshot(tmp_path / "a.PNG").name == "a.PNG"
    assert (tmp_path / "case_1.5mm.png").is_file()


def test_screenshot_scale(renderer, tmp_path):
    renderer.add(sources.sphere())
    rgb = _read_png(renderer.screenshot(tmp_path / "big.png", scale=2))
    assert rgb.shape[:2] == (300, 400)


def test_add_accepts_actors_and_polydata(renderer):
    renderer.add(render.axes(scale=2), sources.cube(), render.labels(sources.triangle(
        (0, 0, 0), (1, 0, 0), (0, 1, 0))))
    assert renderer.renderer.GetViewProps().GetNumberOfItems() == 3
    renderer.render()


def test_labels_with_values(renderer):
    line = sources.polyline([(0, 0, 0), (1, 0, 0), (2, 0, 0)])
    a = render.labels(line, values=[37.0, 38, 39])
    texts = a.GetMapper().GetInput().GetPointData().GetAbstractArray("labels")
    assert [texts.GetValue(i) for i in range(3)] == ["37", "38", "39"]
    b = render.labels(line, values=[0.5, 1, 2])
    texts = b.GetMapper().GetInput().GetPointData().GetAbstractArray("labels")
    assert [texts.GetValue(i) for i in range(3)] == ["0.5", "1", "2"]
    assert line.GetPointData().GetNumberOfArrays() == 0  # input unchanged
    renderer.add(a)
    renderer.render()
    with pytest.raises(ValueError):
        render.labels(line, values=[1, 2])


def test_spheres_from_array_and_polydata(renderer):
    pts = np.array([(0, 0, 0), (3, 0, 0)], dtype=float)
    a = render.spheres(pts, radius=0.5)
    assert a.GetBounds() == pytest.approx((-0.5, 3.5, -0.5, 0.5, -0.5, 0.5), abs=0.05)
    renderer.add(a, render.spheres(sources.points(pts)))
    renderer.render()



def test_arrows_direction_and_length(renderer):
    along_x = render.arrows([(0, 0, 0)], [(2, 0, 0)]).GetBounds()
    assert along_x[:2] == pytest.approx((0, 2), abs=1e-6)
    along_z = render.arrows([(0, 5, 0)], [(0, 0, 3)], scale=0.5).GetBounds()
    assert along_z[4:] == pytest.approx((0, 1.5), abs=1e-6)
    a = render.arrows([(0, 0, 0), (0, 5, 0)], [(2, 0, 0), (0, 0, 3)])
    renderer.add(a)
    renderer.render()
    with pytest.raises(ValueError):
        render.arrows([(0, 0, 0)], [(1, 0, 0), (0, 1, 0)])


def test_actor_with_scalar_colors(renderer, tmp_path):
    box = polydata.set_colors(sources.cube(), (0, 255, 0), on="cells")
    renderer.add(render.actor(box, scalars=True))
    renderer.reset_camera()
    rgb = _read_png(renderer.screenshot(tmp_path / "green.png"))
    assert rgb[75, 100, 1] > 100 and rgb[75, 100, 0] < 50


def test_set_camera(renderer):
    renderer.set_camera((0, 0, 10), (0, 0, 0), view_up=(0, 1, 0))
    assert renderer.camera.GetPosition() == (0, 0, 10)


def test_plane_widget_and_iso_surface(renderer):
    vol = np.zeros((20, 20, 20), dtype=np.uint8)
    vol[5:15, 5:15, 5:15] = 200
    img = image.from_numpy(vol)
    surf = image.iso_surface(img, 100)
    assert surf.GetNumberOfPolys() > 0
    b = surf.GetBounds()
    assert 4 < b[0] < 5 and 14 < b[1] < 15
    renderer.add(render.actor(surf))
    for axis in "xyz":
        w = renderer.add_plane_widget(img, axis)
        assert w.GetSliceIndex() == 9  # middle of indices 0..19
    with pytest.raises(ValueError):
        renderer.add_plane_widget(img, "w")
    with pytest.raises(ValueError, match="interpolation"):
        renderer.add_plane_widget(img, "x", interpolation="bilinear")
    w = renderer.add_plane_widget(img, "Z", interpolation="cubic")
    assert w.GetResliceInterpolate() == 2  # VTK_CUBIC_RESLICE
    renderer.render()


def test_show_refuses_offscreen(renderer):
    with pytest.raises(RuntimeError):
        renderer.show()


def test_plane_widget_starts_in_the_middle_of_a_voi(renderer):
    img = image.from_numpy(np.zeros((40, 30, 20), dtype=np.uint8))
    voi = image.extract_voi(img, (10, 30, 5, 25, 4, 16))
    for axis, middle in zip("xyz", (20, 15, 10)):
        w = renderer.add_plane_widget(voi, axis)
        assert w.GetSlicePosition() == middle  # world position inside the VOI
        assert w.GetOrigin()["xyz".index(axis) - 1] == voi.GetBounds()[2 * ("xyz".index(axis) - 1)]
