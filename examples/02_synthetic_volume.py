"""
Example 02: a synthetic 3D image - numpy to VTK, threshold, VOI, iso-surface,
slice widgets and saving as NIfTI and .vti.

The volume holds a ball and two straight "vessels" (tubes) on a noisy
background, with anisotropic voxels (0.5 x 0.5 x 1.0 mm).

Run:
    uv run python examples/02_synthetic_volume.py                    # interactive window
    uv run python examples/02_synthetic_volume.py --screenshot a.png # offscreen image

In the window drag the coloured slice planes with the mouse; keys x, y, z
toggle them.

Based on: examples/legacy/test_mklib_createimage.py, test_mklib_planeWidgets.py

Created: 2018.04.23
Updated: 2026.12.07
"""

import argparse
import tempfile
from pathlib import Path

from mk_vtk import image, render, synthetic

SPACING = (0.5, 0.5, 1.0)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--screenshot", type=Path, help="save a PNG instead of opening a window")
    parser.add_argument("--output-dir", type=Path,
                        default=Path(tempfile.gettempdir()) / "mk_vtk_examples",
                        help="where to save the images (default: system temp dir)")
    args = parser.parse_args()

    vol = synthetic.ball_and_tubes(spacing=SPACING)
    image.print_numpy_info(vol, "synthetic volume")
    img = image.from_numpy(vol, spacing=SPACING)
    image.print_info(img, "vtkImageData")

    # Binary mask and a volume of interest (voxel indices x0, x1, y0, y1, z0, z1).
    mask = image.threshold_upper(img, 100, in_value=1, out_value=0)
    voi = image.extract_voi(img, region=(20, 59, 20, 59, 0, 39))
    print("mask voxels:", int(image.to_numpy(mask).sum()), "| VOI dimensions:", voi.GetDimensions())

    # Save: NIfTI keeps the spacing, .vti can be opened in ParaView or vtk.js.
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for name, data in (("volume.nii.gz", img), ("mask.nii.gz", mask), ("volume.vti", img)):
        path = args.output_dir / name
        (image.write_vti if name.endswith(".vti") else image.write_nifti)(data, path)
        print("saved", path)

    surface = image.iso_surface(img, 100)
    r = render.Renderer(offscreen=args.screenshot is not None, title="02 synthetic volume")
    r.add(render.actor(surface, color=(0.9, 0.3, 0.3), opacity=0.35), render.axes(scale=10))
    for axis in "xyz":
        r.add_plane_widget(img, axis, interpolation="linear")
    r.set_camera(position=(-30, -50, 90), focal_point=(20, 20, 20), view_up=(0, 0, 1))
    r.reset_camera()
    if args.screenshot:
        print("saved", r.screenshot(args.screenshot))
        r.close()
    else:
        r.show()


if __name__ == "__main__":
    main()
