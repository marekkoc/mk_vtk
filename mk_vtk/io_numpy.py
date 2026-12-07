"""
Loading and saving 3D images as numpy arrays (without VTK).

``load`` chooses the reader by file extension: NIfTI (.nii, .nii.gz; needs
nibabel), NumPy (.npy), headerless RAW (.raw), MATLAB (.mat; needs scipy) and
VES vessel-tree text files (.ves). ``save_nifti`` writes NIfTI with nibabel.
Optional dependencies are installed with ``mk_vtk[full]``.

(C) MK & AM

Created: 2019.05.30
Updated: 2026.12.07
"""

from pathlib import Path

import numpy as np

__all__ = ["load", "save_nifti"]


def _nibabel():
    try:
        import nibabel
    except ImportError as e:
        raise ImportError("NIfTI support needs nibabel: pip install 'mk_vtk[full]'") from e
    return nibabel


def _suffix(path):
    name = Path(path).name.lower()
    return ".nii.gz" if name.endswith(".nii.gz") else Path(name).suffix


def load(filename, *, with_affine=False, dtype=None, shape=None, order="F", key=None):
    """
    Load an image or array file into a numpy array.

    - ``.nii`` / ``.nii.gz``: data in the stored type; with ``with_affine=True``
      returns ``(data, affine)`` (4x4 voxel-to-world matrix).
    - ``.npy``: the saved array.
    - ``.raw``: needs ``dtype`` and ``shape``; ``order="F"`` means x changes
      fastest in the file (as in ``image.read_raw``), ``"C"`` means z fastest.
    - ``.mat``: the variable ``key``; may be omitted if the file holds one variable.
    - ``.ves``: whitespace-separated numbers after one header line, as float.
    """
    path = Path(filename)
    suffix = _suffix(path)
    if with_affine and suffix not in (".nii", ".nii.gz"):
        raise ValueError("with_affine=True is only supported for NIfTI files")

    if suffix in (".nii", ".nii.gz"):
        nii = _nibabel().load(path)
        data = np.asanyarray(nii.dataobj)
        return (data, nii.affine) if with_affine else data
    if suffix == ".npy":
        return np.load(path)
    if suffix == ".raw":
        if dtype is None or shape is None:
            raise ValueError("RAW files need dtype and shape")
        return np.fromfile(path, dtype=dtype).reshape(shape, order=order)
    if suffix == ".mat":
        try:
            from scipy.io import loadmat
        except ImportError as e:
            raise ImportError("MAT support needs scipy: pip install 'mk_vtk[full]'") from e
        variables = {k: v for k, v in loadmat(path).items() if not k.startswith("__")}
        if key is None:
            if len(variables) != 1:
                raise ValueError(f"give key=, the file holds: {sorted(variables)}")
            key = next(iter(variables))
        return variables[key]
    if suffix == ".ves":
        return np.loadtxt(path, dtype=float, skiprows=1)
    raise ValueError(f"unsupported file type: {path.name}")


def save_nifti(array, filename, affine=None, spacing=None, header_from=None):
    """
    Save a numpy array as NIfTI, keeping its data type (bool is saved as uint8).

    The voxel-to-world matrix is taken from, in this order: ``affine``,
    ``header_from`` (a NIfTI file name or nibabel image, whose header is also
    copied), ``spacing`` (diagonal matrix), or the identity.
    """
    nib = _nibabel()
    array = np.asarray(array)
    if array.dtype == bool:
        array = array.astype(np.uint8)
    header = None
    if header_from is not None:
        ref = nib.load(header_from) if isinstance(header_from, (str, Path)) else header_from
        header = ref.header.copy()
        if affine is None:
            affine = ref.affine
    if affine is None:
        affine = np.diag([*(spacing if spacing is not None else (1.0, 1.0, 1.0)), 1.0])
    img = nib.Nifti1Image(array, affine, header)
    img.set_data_dtype(array.dtype)
    nib.save(img, str(filename))
