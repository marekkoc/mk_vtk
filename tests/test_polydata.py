"""
Tests for mk_vtk.sources, mk_vtk.polydata and mk_vtk.mesh_io on small synthetic shapes.

Created: 2026.12.07
Updated: 2026.12.08
"""

import numpy as np
import pytest
from vtkmodules.util.numpy_support import vtk_to_numpy
from vtkmodules.vtkFiltersCore import vtkFeatureEdges, vtkMassProperties

from mk_vtk import mesh_io, polydata, sources


def _points(poly):
    return vtk_to_numpy(poly.GetPoints().GetData())


def _triangles(poly):
    return vtk_to_numpy(poly.GetPolys().GetConnectivityArray()).reshape(-1, 3)


def _volume(poly):
    mp = vtkMassProperties()
    mp.SetInputData(poly)
    mp.Update()
    return mp.GetVolume()


def _open_edges(poly):
    fe = vtkFeatureEdges()
    fe.SetInputData(poly)
    fe.BoundaryEdgesOn()
    fe.NonManifoldEdgesOn()
    fe.FeatureEdgesOff()
    fe.ManifoldEdgesOff()
    fe.Update()
    return fe.GetOutput().GetNumberOfCells()


# --- sources -----------------------------------------------------------------

def test_points_and_polyline():
    coords = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (1, 1, 1)]
    assert sources.points(coords).GetNumberOfVerts() == 4
    line = sources.polyline(coords)
    assert line.GetNumberOfPoints() == 4
    assert line.GetNumberOfLines() == 3


def test_triangle_and_mesh():
    tri = sources.triangle((0, 0, 0), (1, 0, 0), (0, 1, 0))
    assert tri.GetNumberOfPolys() == 1
    quad = sources.mesh([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], [[0, 1, 2, 3]])
    assert quad.GetCell(0).GetNumberOfPoints() == 4


def test_cube_and_sphere_bounds():
    assert sources.cube((1, 2, 3), (2, 4, 6)).GetBounds() == (0, 2, 0, 4, 0, 6)
    b = sources.sphere((0, 0, 0), radius=2.0).GetBounds()
    assert b[1] == pytest.approx(2.0, abs=0.05)


def test_cubes_at_points():
    poly = sources.cubes_at_points([(0, 0, 0), (5, 0, 0)], size=1.0)
    assert poly.GetBounds() == (-0.5, 5.5, -0.5, 0.5, -0.5, 0.5)
    assert poly.GetNumberOfPolys() == 12  # 6 faces per cube


def test_cubes_at_points_values_and_anisotropic_size():
    poly = sources.cubes_at_points([(0, 0, 0), (5, 0, 0)], size=(1, 1, 4), values=[10, 20])
    assert poly.GetBounds() == (-0.5, 5.5, -0.5, 0.5, -2, 2)
    scalars = vtk_to_numpy(poly.GetPointData().GetScalars())
    pts = _points(poly)
    np.testing.assert_array_equal(scalars[pts[:, 0] < 1], 10)
    np.testing.assert_array_equal(scalars[pts[:, 0] > 4], 20)
    with pytest.raises(ValueError):
        sources.cubes_at_points([(0, 0, 0)], values=[1, 2])


def test_tubes_bounds_and_radius():
    starts, ends, radii = [(0, 0, 0), (10, 0, 0)], [(10, 0, 0), (10, 10, 0)], [1.0, 0.5]
    plain = sources.tubes(starts, ends, radii, joints=False)
    b = plain.GetBounds()
    assert (b[0], b[1], b[3]) == pytest.approx((0, 10.5, 10), abs=1e-6)  # radius 1 along x, 0.5 along y
    assert b[5] == pytest.approx(1.0, abs=1e-6)
    joined = sources.tubes(starts, ends, radii, sides=8)
    assert joined.GetBounds()[0] == pytest.approx(-1.0, abs=0.05)  # sphere at the first start
    assert joined.GetNumberOfPolys() > plain.GetNumberOfPolys()
    r = vtk_to_numpy(joined.GetPointData().GetScalars())
    assert joined.GetPointData().GetScalars().GetName() == "radius"
    assert set(np.unique(r)) == {0.5, 1.0}
    with pytest.raises(ValueError):
        sources.tubes(starts, ends, [1.0])


def test_tubes_values():
    for joints in (False, True):
        poly = sources.tubes([(0, 0, 0), (10, 0, 0)], [(10, 0, 0), (10, 10, 0)], [1.0, 0.5],
                             joints=joints, values=[3, 7])
        assert poly.GetPointData().GetScalars().GetName() == "values"
        v = vtk_to_numpy(poly.GetPointData().GetArray("values"))
        r = vtk_to_numpy(poly.GetPointData().GetArray("radius"))
        assert set(np.unique(v)) == {3, 7}
        np.testing.assert_array_equal(v == 3, r == 1.0)  # value follows its segment
    with pytest.raises(ValueError):
        sources.tubes([(0, 0, 0)], [(1, 0, 0)], [1.0], values=[1, 2])


def test_triangle_strip():
    vert = sources.triangle_strip_vertices((0, 0, 0), (4, 0, 0), (0, 1, 0), k=4)
    assert vert.shape == (10, 3)
    np.testing.assert_array_equal(vert[1], (0, 1, 0))
    tri = polydata.triangulate(sources.triangle_strip(vert))
    assert tri.GetNumberOfPolys() == 8


def test_voxel_surface_single_voxel_is_closed_and_outward():
    mask = np.zeros((3, 3, 3), dtype=bool)
    mask[1, 1, 1] = True
    poly = sources.voxel_surface(mask, spacing=(2, 2, 2))
    assert poly.GetNumberOfPoints() == 8
    assert poly.GetNumberOfPolys() == 12
    assert poly.GetBounds() == (1, 3, 1, 3, 1, 3)
    assert _open_edges(poly) == 0
    pts, tri = _points(poly), _triangles(poly)
    a, b, c = pts[tri[:, 0]], pts[tri[:, 1]], pts[tri[:, 2]]
    normals = np.cross(b - a, c - a)
    outward = (a + b + c) / 3 - (2, 2, 2)
    assert np.all(np.einsum("ij,ij->i", normals, outward) > 0)


def test_voxel_surface_two_voxels_share_a_face():
    mask = np.zeros((2, 1, 1), dtype=bool)
    mask[:] = True
    poly = sources.voxel_surface(mask)
    assert poly.GetNumberOfPoints() == 12
    assert poly.GetNumberOfPolys() == 20
    assert _volume(poly) == pytest.approx(2.0)
    assert _open_edges(poly) == 0


def test_voxel_surface_empty_mask():
    assert sources.voxel_surface(np.zeros((2, 2, 2))).GetNumberOfPoints() == 0


# --- polydata ----------------------------------------------------------------

def test_append_and_clean():
    a = sources.triangle((0, 0, 0), (1, 0, 0), (0, 1, 0))
    b = sources.triangle((1, 0, 0), (0, 1, 0), (1, 1, 0))
    joined = polydata.append([a, b])
    assert joined.GetNumberOfPoints() == 6
    assert joined.GetNumberOfPolys() == 2
    assert polydata.clean(joined).GetNumberOfPoints() == 4


def test_outline_and_edges():
    box = sources.cube(size=(1, 2, 3))
    out = polydata.outline(box)
    assert out.GetNumberOfLines() == 12
    assert out.GetBounds() == box.GetBounds()
    # vtkCubeSource duplicates corners per face (24 points); merge them first
    assert polydata.edges(polydata.clean(box)).GetNumberOfLines() == 12


def test_set_colors_single_and_per_cell():
    box = sources.cube()
    polydata.set_colors(box, (255, 0, 0), on="points")
    rgb = vtk_to_numpy(box.GetPointData().GetScalars())
    assert rgb.shape == (box.GetNumberOfPoints(), 3)
    assert np.all(rgb == (255, 0, 0))
    per_cell = np.arange(18).reshape(6, 3)
    polydata.set_colors(box, per_cell, on="cells")
    np.testing.assert_array_equal(vtk_to_numpy(box.GetCellData().GetScalars()), per_cell)
    with pytest.raises(ValueError):
        polydata.set_colors(box, per_cell, on="points")


def test_delete_cell():
    box = sources.cube()
    assert polydata.delete_cell(box, 0).GetNumberOfPolys() == 5


# --- mesh_io -----------------------------------------------------------------

@pytest.mark.parametrize("ext", ["stl", "vtk", "vtp"])
def test_mesh_io_roundtrip(tmp_path, ext):
    poly = polydata.triangulate(sources.cube((1, 2, 3), (2, 2, 2)))
    path = tmp_path / f"cube.{ext}"
    getattr(mesh_io, f"write_{ext}")(poly, path)
    back = getattr(mesh_io, f"read_{ext}")(path)
    assert back.GetNumberOfPolys() == 12
    assert back.GetBounds() == pytest.approx(poly.GetBounds())


def test_stl_ascii(tmp_path):
    path = tmp_path / "tri.stl"
    mesh_io.write_stl(sources.triangle((0, 0, 0), (1, 0, 0), (0, 1, 0)), path, binary=False)
    assert path.read_text().startswith("solid")
    assert mesh_io.read_stl(path).GetNumberOfPolys() == 1
