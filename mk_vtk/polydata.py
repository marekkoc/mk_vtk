"""
vtkPolyData helpers: info, colors, cleaning, triangulation, appending, outline, edges.

Functions return new ``vtkPolyData`` objects; only ``set_colors`` and
``delete_cell`` modify their input in place (and return it for convenience).

(C) MK & AM

Created: 2019.06.14
Updated: 2026.12.07
"""

import numpy as np
from vtkmodules.util.numpy_support import numpy_to_vtk
from vtkmodules.vtkCommonCore import VTK_UNSIGNED_CHAR
from vtkmodules.vtkFiltersCore import (
    vtkAppendPolyData,
    vtkCleanPolyData,
    vtkExtractEdges,
    vtkTriangleFilter,
)
from vtkmodules.vtkFiltersModeling import vtkOutlineFilter

__all__ = [
    "print_info",
    "set_colors",
    "clean",
    "triangulate",
    "append",
    "outline",
    "edges",
    "delete_cell",
]


def print_info(poly, name="PolyData", points=False, cells=False):
    """Print the number of points and cells; optionally list points and cells."""
    print(f"*** {name} ***")
    print("points =", poly.GetNumberOfPoints())
    print("cells  =", poly.GetNumberOfCells())
    if points:
        for i in range(poly.GetNumberOfPoints()):
            print(f"\tpoint {i}: {poly.GetPoint(i)}")
    if cells:
        for i in range(poly.GetNumberOfCells()):
            cell = poly.GetCell(i)
            ids = [cell.GetPointId(k) for k in range(cell.GetNumberOfPoints())]
            print(f"\tcell {i} ({cell.GetClassName()}): points {ids}")


def set_colors(poly, colors, on="points", name="Colors"):
    """
    Set RGB colors (0-255) as the active scalars of points or cells.

    ``colors`` is one (r, g, b) triple for all elements, or an (N, 3) array
    with one row per point (``on="points"``) or cell (``on="cells"``).
    """
    if on == "points":
        data, n = poly.GetPointData(), poly.GetNumberOfPoints()
    elif on == "cells":
        data, n = poly.GetCellData(), poly.GetNumberOfCells()
    else:
        raise ValueError(f"on must be 'points' or 'cells', got {on!r}")
    rgb = np.asarray(colors, dtype=np.uint8)
    if rgb.shape == (3,):
        rgb = np.tile(rgb, (n, 1))
    if rgb.shape != (n, 3):
        raise ValueError(f"expected 3 values or an ({n}, 3) array, got shape {rgb.shape}")
    array = numpy_to_vtk(rgb, deep=True, array_type=VTK_UNSIGNED_CHAR)
    array.SetName(name)
    data.SetScalars(array)
    poly.Modified()
    return poly


def clean(poly, tolerance=0.0):
    """
    Merge duplicate points and remove degenerate cells.

    ``tolerance`` is a fraction of the bounding box diagonal (0 = exact duplicates only).
    """
    f = vtkCleanPolyData()
    f.SetInputData(poly)
    f.SetTolerance(tolerance)
    f.PointMergingOn()
    f.Update()
    return f.GetOutput()


def triangulate(poly):
    """Convert polygons and strips to triangles."""
    f = vtkTriangleFilter()
    f.SetInputData(poly)
    f.Update()
    return f.GetOutput()


def append(polys):
    """Append a list of polydata into one polydata (points are not merged; see ``clean``)."""
    f = vtkAppendPolyData()
    for p in polys:
        f.AddInputData(p)
    f.Update()
    return f.GetOutput()


def outline(dataset):
    """Return the bounding box of any VTK dataset as 12 lines."""
    f = vtkOutlineFilter()
    f.SetInputData(dataset)
    f.Update()
    return f.GetOutput()


def edges(poly):
    """Return the edges of all cells as lines (a wireframe of the object)."""
    f = vtkExtractEdges()
    f.SetInputData(poly)
    f.Update()
    return f.GetOutput()


def delete_cell(poly, cell_id):
    """Remove one cell from ``poly`` in place and return it."""
    poly.BuildLinks()
    poly.DeleteCell(cell_id)
    poly.RemoveDeletedCells()
    return poly
