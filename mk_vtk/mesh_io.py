"""
Reading and writing surfaces (vtkPolyData): STL, legacy VTK (.vtk) and XML VTK (.vtp).

``.vtp`` files can be opened in ParaView and in browser viewers such as vtk.js.

(C) MK & AM

Created: 2019.02.20
Updated: 2026.12.07
"""

from vtkmodules.vtkFiltersGeometry import vtkGeometryFilter
from vtkmodules.vtkIOGeometry import vtkSTLReader, vtkSTLWriter
from vtkmodules.vtkIOLegacy import vtkDataSetReader, vtkPolyDataWriter
from vtkmodules.vtkIOXML import vtkXMLPolyDataReader, vtkXMLPolyDataWriter

__all__ = [
    "read_stl",
    "write_stl",
    "read_vtk",
    "write_vtk",
    "read_vtp",
    "write_vtp",
]


def read_stl(filename):
    """Read an STL file (ASCII or binary)."""
    reader = vtkSTLReader()
    reader.SetFileName(str(filename))
    reader.Update()
    return reader.GetOutput()


def write_stl(poly, filename, binary=True):
    """Write polydata as STL; polygons should be triangles (see ``polydata.triangulate``)."""
    writer = vtkSTLWriter()
    writer.SetInputData(poly)
    writer.SetFileName(str(filename))
    if binary:
        writer.SetFileTypeToBinary()
    else:
        writer.SetFileTypeToASCII()
    writer.Write()


def read_vtk(filename):
    """
    Read a legacy VTK file (.vtk) as polydata.

    Polydata files are returned as they are; other datasets (e.g. unstructured
    grids) are converted to their outer surface.
    """
    reader = vtkDataSetReader()
    reader.SetFileName(str(filename))
    reader.Update()
    data = reader.GetOutput()
    if data is None:
        raise OSError(f"cannot read a VTK dataset from {filename}")
    if data.IsA("vtkPolyData"):
        return data
    geometry = vtkGeometryFilter()
    geometry.SetInputData(data)
    geometry.Update()
    return geometry.GetOutput()


def write_vtk(poly, filename, binary=False):
    """Write polydata as a legacy VTK file (.vtk)."""
    writer = vtkPolyDataWriter()
    writer.SetInputData(poly)
    writer.SetFileName(str(filename))
    if binary:
        writer.SetFileTypeToBinary()
    else:
        writer.SetFileTypeToASCII()
    writer.Write()


def read_vtp(filename):
    """Read an XML VTK polydata file (.vtp)."""
    reader = vtkXMLPolyDataReader()
    reader.SetFileName(str(filename))
    reader.Update()
    return reader.GetOutput()


def write_vtp(poly, filename):
    """Write polydata as an XML VTK file (.vtp), e.g. for ParaView or vtk.js."""
    writer = vtkXMLPolyDataWriter()
    writer.SetInputData(poly)
    writer.SetFileName(str(filename))
    writer.Write()
