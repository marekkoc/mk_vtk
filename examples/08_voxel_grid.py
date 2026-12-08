"""
Example 08: a small region of an MR volume drawn voxel by voxel, as boxes with
visible edges, to show the voxel grid and the anisotropic voxel size.

The sagittal T2 TSE scan of a 3D-printed phantom has 0.33 x 0.33 mm pixels but
2.2 mm slices. Each voxel of the region becomes a box of exactly that size,
placed at the voxel's position in mm and shaded by its intensity (grey scale).

Needs the data file ``t2_tse/t2_tse_sag_2mm.nii.gz`` (not in the repository).
It is looked for in ``--data-dir`` if given, otherwise in the ``MK_VTK_DATA``
environment variable and then ``data_local/`` in the repository.

Run:
    uv run python examples/08_voxel_grid.py                       # interactive window
    uv run python examples/08_voxel_grid.py --screenshot a.png    # offscreen image
    uv run python examples/08_voxel_grid.py --output-dir out      # also save the boxes (.vtp)
    uv run python examples/08_voxel_grid.py --region 250 300 220 260 30 32

Based on: examples/legacy/test_siatka-obrazu.py

Created: 2019.07.12
Updated: 2026.12.08
"""

import argparse
import os
import sys
from pathlib import Path

import numpy as np
from vtkmodules.vtkCommonCore import vtkLookupTable

from mk_vtk import image, mesh_io, render, sources

DATA_FILE = Path("t2_tse") / "t2_tse_sag_2mm.nii.gz"
REGION = (275, 330, 235, 269, 29, 30)  # x0, x1, y0, y1, z0, z1 (voxel indices, inclusive)
MAX_VOXELS = 50_000                    # more boxes make the window slow


def find_data(data_dir):
    """Return the path of DATA_FILE or exit with a message saying where it was looked for."""
    if data_dir:  # an explicit folder is the only place looked at
        candidates = [data_dir]
    else:
        candidates = [os.environ.get("MK_VTK_DATA"),
                      Path(__file__).resolve().parents[1] / "data_local"]
    for d in candidates:
        if d and (Path(d) / DATA_FILE).is_file():
            return Path(d) / DATA_FILE
    tried = [str(Path(d) / DATA_FILE) for d in candidates if d]
    sys.exit("Data file not found. Tried:\n  " + "\n  ".join(tried)
             + "\nGive the data folder with --data-dir or MK_VTK_DATA.")


def grey_scale(vmin, vmax):
    """Lookup table from black (vmin) to white (vmax)."""
    lut = vtkLookupTable()
    lut.SetTableRange(vmin, vmax)
    lut.SetHueRange(0, 0)
    lut.SetSaturationRange(0, 0)
    lut.SetValueRange(0, 1)
    lut.Build()
    return lut


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--data-dir", type=Path, help="folder that contains t2_tse/")
    parser.add_argument("--region", type=int, nargs=6, default=REGION,
                        metavar=("X0", "X1", "Y0", "Y1", "Z0", "Z1"),
                        help="voxel index ranges, inclusive (default: %(default)s)")
    parser.add_argument("--screenshot", type=Path, help="save a PNG instead of opening a window")
    parser.add_argument("--output-dir", type=Path, help="save the boxes here (.vtp)")
    args = parser.parse_args()

    path = find_data(args.data_dir)
    print("reading", path)
    img = image.read_nifti(path)
    image.print_info(img, path.name)

    vol = image.to_numpy(img)
    x0, x1, y0, y1, z0, z1 = args.region
    if not (0 <= x0 <= x1 < vol.shape[0] and 0 <= y0 <= y1 < vol.shape[1] and 0 <= z0 <= z1 < vol.shape[2]):
        sys.exit(f"--region must lie inside the volume {vol.shape} and have x0 <= x1, y0 <= y1, z0 <= z1")
    idx = np.stack(np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1), np.arange(z0, z1 + 1),
                               indexing="ij"), axis=-1).reshape(-1, 3)
    if len(idx) > MAX_VOXELS:
        sys.exit(f"--region has {len(idx)} voxels, at most {MAX_VOXELS} are allowed")

    spacing = np.asarray(img.GetSpacing())
    centres = np.asarray(img.GetOrigin()) + idx * spacing  # voxel centres in mm
    values = vol[idx[:, 0], idx[:, 1], idx[:, 2]]
    boxes = sources.cubes_at_points(centres, size=spacing, values=values)
    print(f"region {args.region}: {len(idx)} voxels of {spacing[0]:.2f} x {spacing[1]:.2f} x {spacing[2]:.2f} mm, "
          f"values {values.min()}..{values.max()}")

    if args.output_dir:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        out = args.output_dir / "t2_tse_sag_2mm_voxels.vtp"
        mesh_io.write_vtp(boxes, out)
        print("saved", out)

    a = render.actor(boxes, scalars=True, edges=True, edge_color=(1.0, 0.6, 0.1))
    a.GetMapper().SetLookupTable(grey_scale(values.min(), values.max()))
    a.GetMapper().UseLookupTableScalarRangeOn()

    r = render.Renderer(offscreen=args.screenshot is not None, title="08 voxel grid")
    r.add(a)
    middle = centres.mean(axis=0)
    r.set_camera(position=middle + (-25, -30, 35), focal_point=middle, view_up=(0, 0, 1))
    r.reset_camera()
    if args.screenshot:
        print("saved", r.screenshot(args.screenshot))
        r.close()
    else:
        r.show()


if __name__ == "__main__":
    main()
