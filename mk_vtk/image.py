"""
3D image helpers: reading and writing (NIfTI, DICOM, RAW, .vtk, .vti), numpy
conversion, info, VOI extraction, resampling, thresholding, edges (gradient
magnitude) and iso-surfaces.

All functions take and return ``vtkImageData`` (except the numpy converters).
numpy arrays use (x, y, z) axis order, matching ``vtkImageData.GetDimensions()``.

(C) MK

Created: 2018.04.23
Updated: 2026.12.08
"""

import numpy as np
from vtkmodules.util.numpy_support import numpy_to_vtk, vtk_to_numpy
from vtkmodules.vtkCommonCore import VTK_UNSIGNED_CHAR
from vtkmodules.vtkCommonDataModel import vtkImageData
from vtkmodules.vtkFiltersCore import vtkFlyingEdges3D
from vtkmodules.vtkImagingCore import vtkExtractVOI, vtkImageCast, vtkImageReslice
from vtkmodules.vtkImagingGeneral import vtkImageGaussianSmooth, vtkImageGradientMagnitude
from vtkmodules.vtkIOImage import (
    vtkDICOMImageReader,
    vtkImageReader,
    vtkNIFTIImageReader,
    vtkNIFTIImageWriter,
)
from vtkmodules.vtkIOLegacy import vtkStructuredPointsReader, vtkStructuredPointsWriter
from vtkmodules.vtkIOXML import vtkXMLImageDataReader, vtkXMLImageDataWriter

try:  # VTK >= 9.7: vtkImageThreshold is deprecated
    from vtkmodules.vtkImagingCore import vtkImageBinaryThreshold
except ImportError:
    vtkImageBinaryThreshold = None
    from vtkmodules.vtkImagingCore import vtkImageThreshold

__all__ = [
    "read_dicom",
    "read_raw",
    "read_vtk",
    "read_nifti",
    "read_vti",
    "write_vtk",
    "write_nifti",
    "write_vti",
    "to_numpy",
    "from_numpy",
    "print_info",
    "print_numpy_info",
    "extract_voi",
    "resample",
    "threshold_upper",
    "gradient_magnitude",
    "iso_surface",
]


# --- Readers -----------------------------------------------------------------

def read_dicom(folder):
    """Read a DICOM series from a folder."""
    reader = vtkDICOMImageReader()
    reader.SetDirectoryName(str(folder))
    reader.Update()
    return reader.GetOutput()


def read_raw(filename, extent=(0, 255, 0, 255, 0, 255), spacing=(1.0, 1.0, 1.0),
             origin=(0.0, 0.0, 0.0), scalar_type=VTK_UNSIGNED_CHAR, big_endian=False):
    """
    Read a headerless RAW volume (one scalar component).

    Voxels are read in file order, x fastest (no y flip), so the result matches
    ``np.fromfile(...).reshape(shape, order="F")``.
    """
    reader = vtkImageReader()
    reader.FileLowerLeftOn()
    reader.SetDataScalarType(scalar_type)
    reader.SetFileDimensionality(3)
    reader.SetDataExtent(*extent)
    reader.SetDataSpacing(*spacing)
    reader.SetDataOrigin(*origin)
    reader.SetNumberOfScalarComponents(1)
    if big_endian:
        reader.SetDataByteOrderToBigEndian()
    else:
        reader.SetDataByteOrderToLittleEndian()
    reader.SetFileName(str(filename))
    reader.Update()
    return reader.GetOutput()


def read_vtk(filename):
    """Read a legacy VTK structured points file (.vtk)."""
    reader = vtkStructuredPointsReader()
    reader.SetFileName(str(filename))
    reader.Update()
    return reader.GetOutput()


def read_nifti(filename, with_reader=False):
    """
    Read a NIfTI file (.nii, .nii.gz).

    With ``with_reader=True`` returns ``(image, reader)``; pass the reader to
    ``write_nifti(..., header_from=reader)`` to keep the original header.
    """
    reader = vtkNIFTIImageReader()
    reader.SetFileName(str(filename))
    reader.Update()
    image = reader.GetOutput()
    return (image, reader) if with_reader else image


def read_vti(filename):
    """Read an XML VTK image file (.vti)."""
    reader = vtkXMLImageDataReader()
    reader.SetFileName(str(filename))
    reader.Update()
    return reader.GetOutput()


# --- Writers -----------------------------------------------------------------

def write_vtk(image, filename):
    """Write an image as a legacy VTK structured points file (.vtk)."""
    writer = vtkStructuredPointsWriter()
    writer.SetInputData(image)
    writer.SetFileName(str(filename))
    writer.Write()


def write_nifti(image, filename, header_from=None):
    """
    Write an image as NIfTI (.nii, .nii.gz).

    ``header_from``: a ``vtkNIFTIImageReader`` whose header, qfac and
    q/s-form matrices are copied to the output file.
    """
    writer = vtkNIFTIImageWriter()
    writer.SetInputData(image)
    writer.SetFileName(str(filename))
    if header_from is not None:
        writer.SetNIFTIHeader(header_from.GetNIFTIHeader())
        writer.SetQFac(header_from.GetQFac())
        if header_from.GetTimeDimension() > 1:  # setting 1 would add a 4th dimension
            writer.SetTimeDimension(header_from.GetTimeDimension())
        writer.SetQFormMatrix(header_from.GetQFormMatrix())
        writer.SetSFormMatrix(header_from.GetSFormMatrix())
    writer.Write()


def write_vti(image, filename, compress=True):
    """Write an image as an XML VTK file (.vti), e.g. for ParaView or vtk.js."""
    writer = vtkXMLImageDataWriter()
    writer.SetInputData(image)
    writer.SetFileName(str(filename))
    if not compress:
        writer.SetCompressorTypeToNone()
    writer.Write()


# --- numpy conversion --------------------------------------------------------

def to_numpy(image):
    """
    Return the scalars of a 3D ``vtkImageData`` as a numpy array of shape (x, y, z),
    or (x, y, z, C) for C > 1 components per voxel (e.g. RGB, vectors).
    """
    scalars = image.GetPointData().GetScalars()
    if scalars is None:
        raise ValueError("image has no scalars")
    nx, ny, nz = image.GetDimensions()
    array = vtk_to_numpy(scalars)
    n_comp = scalars.GetNumberOfComponents()
    if n_comp == 1:
        return array.reshape(nx, ny, nz, order="F")
    return array.reshape(nx, ny, nz, n_comp, order="F")


def from_numpy(array, spacing=(1.0, 1.0, 1.0), origin=(0.0, 0.0, 0.0)):
    """
    Create a ``vtkImageData`` from a 3D numpy array of shape (x, y, z).

    The VTK scalar type follows the numpy dtype (a bool mask becomes uint8 0/1);
    the data is copied.
    """
    array = np.asarray(array)
    if array.ndim != 3:
        raise ValueError(f"expected a 3D array, got shape {array.shape}")
    if array.dtype == bool:  # VTK has no bool type
        array = array.astype(np.uint8)
    scalars = numpy_to_vtk(array.ravel(order="F"), deep=True)
    image = vtkImageData()
    image.SetDimensions(*array.shape)
    image.SetSpacing(*spacing)
    image.SetOrigin(*origin)
    image.GetPointData().SetScalars(scalars)
    return image


# --- Info --------------------------------------------------------------------

def print_info(image, name="VTK image"):
    """Print basic geometry and type information about a ``vtkImageData``."""
    title = f"*** {name} ***"
    print(len(title) * "*")
    print(title)
    print(len(title) * "*")
    print("* data dimension =", image.GetDataDimension())
    print("* voxel type     =", image.GetScalarTypeAsString())
    print("* dimensions     =", image.GetDimensions())
    print("* spacing        =", image.GetSpacing())
    print("* origin         =", image.GetOrigin())
    print("* extent         =", image.GetExtent())
    print("* bounds         =", image.GetBounds())
    print("* points         =", image.GetNumberOfPoints())
    print("* diagonal       =", image.GetLength())


def print_numpy_info(array, name="numpy array"):
    """Print min, max, mean, dtype and shape of a numpy array."""
    print(f"*** {name} ***: min={array.min()}, max={array.max()}, "
          f"mean={array.mean():.2f}, dtype={array.dtype}, shape={array.shape}")


# --- Processing --------------------------------------------------------------

def extract_voi(image, region, sample_rate=(1, 1, 1)):
    """Extract a volume of interest; ``region = (x0, x1, y0, y1, z0, z1)`` in voxel indices."""
    voi = vtkExtractVOI()
    voi.SetInputData(image)
    voi.SetVOI(*region)
    voi.SetSampleRate(*sample_rate)
    voi.Update()
    return voi.GetOutput()


_INTERPOLATION = {
    "nearest": "SetInterpolationModeToNearestNeighbor",
    "linear": "SetInterpolationModeToLinear",
    "cubic": "SetInterpolationModeToCubic",
}


def resample(image, spacing=(1.0, 1.0, 1.0), method="cubic"):
    """Resample an image to a new voxel spacing; ``method``: 'nearest', 'linear' or 'cubic'."""
    if method not in _INTERPOLATION:
        raise ValueError(f"method must be one of {list(_INTERPOLATION)}, got {method!r}")
    reslice = vtkImageReslice()
    reslice.SetInputData(image)
    reslice.SetOutputSpacing(*spacing)
    reslice.SetOutputOrigin(image.GetOrigin())
    getattr(reslice, _INTERPOLATION[method])()
    reslice.Update()
    return reslice.GetOutput()


def threshold_upper(image, lower, in_value=255, out_value=0):
    """Set voxels >= ``lower`` to ``in_value`` and the rest to ``out_value``."""
    if vtkImageBinaryThreshold is not None:
        th = vtkImageBinaryThreshold()
        th.SetThresholdFunction(vtkImageBinaryThreshold.THRESHOLD_UPPER)
        th.SetLowerThreshold(lower)
    else:
        th = vtkImageThreshold()
        th.ThresholdByUpper(lower)
    th.SetInputData(image)
    th.SetInValue(in_value)
    th.SetOutValue(out_value)
    th.ReplaceInOn()
    th.ReplaceOutOn()
    th.Update()
    return th.GetOutput()


def gradient_magnitude(image, sigma=1.0):
    """
    Edge map: magnitude of the 3D intensity gradient, as float32.

    The image is first smoothed with a Gaussian of standard deviation ``sigma``
    in voxels (``sigma=0`` skips smoothing). Derivatives use the voxel spacing,
    so the result is in intensity units per mm (or per spacing unit).
    """
    cast = vtkImageCast()
    cast.SetInputData(image)
    cast.SetOutputScalarTypeToFloat()
    cast.Update()
    data = cast.GetOutput()
    if sigma > 0:
        smooth = vtkImageGaussianSmooth()
        smooth.SetInputData(data)
        smooth.SetDimensionality(3)
        smooth.SetStandardDeviations(sigma, sigma, sigma)
        smooth.SetRadiusFactors(3.0, 3.0, 3.0)
        smooth.Update()
        data = smooth.GetOutput()
    grad = vtkImageGradientMagnitude()
    grad.SetInputData(data)
    grad.SetDimensionality(3)
    grad.HandleBoundariesOn()
    grad.Update()
    return grad.GetOutput()


def iso_surface(image, value, normals=True):
    """Iso-surface (marching cubes / flying edges) at ``value`` as triangle polydata."""
    f = vtkFlyingEdges3D()
    f.SetInputData(image)
    f.SetValue(0, value)
    f.SetComputeNormals(normals)
    f.Update()
    return f.GetOutput()
