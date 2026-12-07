"""
Connected-component labelling of 3D binary images (needs scipy: ``mk_vtk[full]``).

Connectivity: 1 = 6 face neighbours, 2 = 18 (faces + edges), 3 = 26 (faces + edges + corners).

(C) MK & AM

Created: 2019.06.18
Updated: 2026.12.07
"""

import numpy as np

try:
    from scipy import ndimage
except ImportError as e:  # pragma: no cover
    raise ImportError("mk_vtk.labeling needs scipy: pip install 'mk_vtk[full]'") from e

__all__ = ["label", "object_sizes", "relabel_by_size", "keep_largest", "remove_small"]


def label(data, connectivity=3):
    """
    Label connected objects (voxels > 0). Returns ``(labels, n)``: an int32 array
    with 0 for background and 1..n for the objects, and the number of objects.
    """
    mask = np.asarray(data) > 0
    structure = ndimage.generate_binary_structure(mask.ndim, connectivity)
    labels, n = ndimage.label(mask, structure)
    return labels.astype(np.int32, copy=False), int(n)


def object_sizes(labels):
    """Voxel count of every label; index 0 is the background."""
    return np.bincount(np.asarray(labels).ravel())


def relabel_by_size(labels):
    """Renumber objects so that 1 is the largest, 2 the second largest, and so on."""
    sizes = object_sizes(labels)
    order = np.argsort(-sizes[1:], kind="stable") + 1  # old labels, largest first
    lut = np.zeros(len(sizes), dtype=np.int32)
    lut[order] = np.arange(1, len(order) + 1)
    return lut[labels]


def keep_largest(data, n=1, connectivity=3):
    """Boolean mask with only the ``n`` largest objects."""
    labels, _ = label(data, connectivity)
    ranked = relabel_by_size(labels)
    return (ranked > 0) & (ranked <= n)


def remove_small(data, min_voxels, connectivity=3):
    """Boolean mask without objects smaller than ``min_voxels``."""
    labels, _ = label(data, connectivity)
    keep = object_sizes(labels) >= min_voxels
    keep[0] = False
    return keep[labels]
