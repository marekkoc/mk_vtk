"""
Simple geometry sources returning vtkPolyData: points, lines, triangles, meshes,
cubes, spheres, triangle strips and the blocky surface of a voxel mask.

(C) MK & AM

Created: 2019.06.14
Updated: 2026.12.07
"""

import numpy as np
from vtkmodules.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
from vtkmodules.vtkCommonCore import vtkPoints
from vtkmodules.vtkCommonDataModel import vtkCellArray, vtkPolyData
from vtkmodules.vtkFiltersCore import vtkGlyph3D
from vtkmodules.vtkFiltersSources import vtkCubeSource, vtkSphereSource

__all__ = [
    "points",
    "polyline",
    "triangle",
    "mesh",
    "cube",
    "sphere",
    "cubes_at_points",
    "triangle_strip_vertices",
    "triangle_strip",
    "voxel_surface",
]


def _vtk_points(coords):
    coords = np.asarray(coords, dtype=float).reshape(-1, 3)
    pts = vtkPoints()
    pts.SetData(numpy_to_vtk(coords, deep=True))
    return pts


def _cells(cells):
    """Build a vtkCellArray from a list of point-id sequences (cells may differ in size)."""
    offsets = np.zeros(len(cells) + 1, dtype=np.int64)
    offsets[1:] = np.cumsum([len(c) for c in cells])
    conn = np.concatenate([np.asarray(c, dtype=np.int64) for c in cells]) if cells else offsets[:0]
    array = vtkCellArray()
    array.SetData(numpy_to_vtkIdTypeArray(offsets, deep=True),
                  numpy_to_vtkIdTypeArray(conn, deep=True))
    return array


def points(coords):
    """Point cloud: one vertex cell per point; ``coords`` is (N, 3)."""
    n = len(np.asarray(coords).reshape(-1, 3))
    poly = vtkPolyData()
    poly.SetPoints(_vtk_points(coords))
    poly.SetVerts(_cells([[i] for i in range(n)]))
    return poly


def polyline(coords):
    """Line segments joining consecutive points of ``coords`` (N, 3)."""
    n = len(np.asarray(coords).reshape(-1, 3))
    poly = vtkPolyData()
    poly.SetPoints(_vtk_points(coords))
    poly.SetLines(_cells([[i, i + 1] for i in range(n - 1)]))
    return poly


def triangle(p1, p2, p3):
    """A single triangle from three (x, y, z) points."""
    return mesh([p1, p2, p3], [[0, 1, 2]])


def mesh(vertices, faces):
    """Polygonal mesh from vertices (N, 3) and faces (lists of vertex indices)."""
    poly = vtkPolyData()
    poly.SetPoints(_vtk_points(vertices))
    poly.SetPolys(_cells([list(f) for f in faces]))
    return poly


def cube(center=(0.0, 0.0, 0.0), size=(1.0, 1.0, 1.0)):
    """Axis-aligned box with the given center and side lengths."""
    src = vtkCubeSource()
    src.SetCenter(*center)
    src.SetXLength(size[0])
    src.SetYLength(size[1])
    src.SetZLength(size[2])
    src.Update()
    return src.GetOutput()


def sphere(center=(0.0, 0.0, 0.0), radius=1.0, resolution=16):
    """Sphere with the given center, radius and theta/phi resolution."""
    src = vtkSphereSource()
    src.SetCenter(*center)
    src.SetRadius(radius)
    src.SetThetaResolution(resolution)
    src.SetPhiResolution(resolution)
    src.Update()
    return src.GetOutput()


def cubes_at_points(coords, size=1.0, values=None):
    """
    One cube of side ``size`` (a number or (sx, sy, sz)) centred at each point
    of ``coords`` (N, 3). With ``values`` (N,) every cube gets its value as point
    scalars named "values" (e.g. voxel intensities, for colouring).
    """
    s = np.broadcast_to(np.asarray(size, dtype=float), (3,))
    centres = points(coords)
    if values is not None:
        values = np.asarray(values, dtype=float).reshape(-1)
        if len(values) != centres.GetNumberOfPoints():
            raise ValueError(f"expected {centres.GetNumberOfPoints()} values, got {len(values)}")
        scalars = numpy_to_vtk(values, deep=True)
        scalars.SetName("values")
        centres.GetPointData().SetScalars(scalars)
    glyph = vtkGlyph3D()
    glyph.SetInputData(centres)
    glyph.SetSourceData(cube(size=s))
    glyph.ScalingOff()
    glyph.SetColorModeToColorByScalar()
    glyph.Update()
    return glyph.GetOutput()


def triangle_strip_vertices(p0, p1, height, k=4):
    """
    Vertices of a strip of 2*k triangles between segment p0-p1 and the same
    segment shifted by vector ``height``. Returns a (2*(k+1), 3) array in
    triangle-strip order (bottom, top, bottom, top, ...).
    """
    p0, p1, height = (np.asarray(v, dtype=float) for v in (p0, p1, height))
    bottom = np.linspace(p0, p1, k + 1)
    vert = np.empty((2 * (k + 1), 3))
    vert[0::2] = bottom
    vert[1::2] = bottom + height
    return vert


def triangle_strip(vertices):
    """Triangle strip through ``vertices`` (N, 3), e.g. from ``triangle_strip_vertices``."""
    poly = vtkPolyData()
    poly.SetPoints(_vtk_points(vertices))
    poly.SetStrips(_cells([list(range(len(vertices)))]))
    return poly


# Corners (as 0/1 offsets from a voxel's lower corner) of the face on each side,
# ordered counter-clockwise when seen from outside, so normals point outwards.
_FACES = {
    (1, 0, 0): [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)],
    (-1, 0, 0): [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)],
    (0, 1, 0): [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)],
    (0, -1, 0): [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)],
    (0, 0, 1): [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)],
    (0, 0, -1): [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)],
}


def voxel_surface(mask, spacing=(1.0, 1.0, 1.0), origin=(0.0, 0.0, 0.0)):
    """
    Blocky surface of a 3D binary mask (x, y, z): two triangles for every voxel
    face that touches the background. Shared corners are merged, so the result
    is a closed, consistently oriented triangle mesh (ready for ``write_stl``).

    Voxel (i, j, k) is centred at ``origin + (i, j, k) * spacing``, as in ``image.from_numpy``.
    """
    mask = np.asarray(mask, dtype=bool)
    if mask.ndim != 3:
        raise ValueError(f"expected a 3D mask, got shape {mask.shape}")
    padded = np.pad(mask, 1)
    corners, quads = [], []
    for (dx, dy, dz), face in _FACES.items():
        neighbour = np.roll(padded, shift=(-dx, -dy, -dz), axis=(0, 1, 2))
        idx = np.argwhere(padded & ~neighbour) - 1  # voxel indices in the original mask
        if len(idx) == 0:
            continue
        start = sum(len(c) for c in corners)
        corners.append((idx[:, None, :] + np.asarray(face)[None, :, :]).reshape(-1, 3))
        quads.append(start + np.arange(4 * len(idx)).reshape(-1, 4))
    if not corners:
        return vtkPolyData()
    corners = np.concatenate(corners)
    quads = np.concatenate(quads)
    unique, inverse = np.unique(corners, axis=0, return_inverse=True)
    quads = inverse.reshape(-1)[quads]
    triangles = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
    spacing = np.asarray(spacing, dtype=float)
    coords = np.asarray(origin, dtype=float) + (unique - 0.5) * spacing
    return mesh(coords, triangles)
