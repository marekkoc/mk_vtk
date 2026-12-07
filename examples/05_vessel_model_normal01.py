"""
Example 05: a numerical model of a vessel tree (``normal01``, 256^3 RAW volume) -
reading RAW data, a volume of interest, an iso-surface and slice widgets.

Needs the data file ``normal01/normal01_4000_036_5_256_N00.raw`` (not in the
repository). It is looked for in ``--data-dir`` if given, otherwise in the
``MK_VTK_DATA`` environment variable and then ``data_local/`` in the repository.

Run:
    uv run python examples/05_vessel_model_normal01.py                    # interactive window
    uv run python examples/05_vessel_model_normal01.py --screenshot a.png # offscreen image
    uv run python examples/05_vessel_model_normal01.py --whole            # whole volume, no VOI

Based on: examples/legacy/test_mklib_planeWidgets.py

Created: 2019.04.11
Updated: 2026.12.07
"""

import argparse
import os
import sys
from pathlib import Path

from mk_vtk import image, render

DATA_FILE = Path("normal01") / "normal01_4000_036_5_256_N00.raw"
EXTENT = (0, 255, 0, 255, 0, 255)          # 256^3 voxels, uint8
VOI = (100, 150, 100, 160, 100, 180)       # x0, x1, y0, y1, z0, z1 (voxel indices)
ISO_VALUE = 30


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


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--data-dir", type=Path, help="folder that contains normal01/")
    parser.add_argument("--whole", action="store_true", help="show the whole volume, not only the VOI")
    parser.add_argument("--screenshot", type=Path, help="save a PNG instead of opening a window")
    parser.add_argument("--output-dir", type=Path, help="not used (kept for a common interface)")
    args = parser.parse_args()

    path = find_data(args.data_dir)
    print("reading", path)
    img = image.read_raw(path, extent=EXTENT)
    image.print_info(img, path.name)
    if not args.whole:
        img = image.extract_voi(img, VOI)
        image.print_info(img, "volume of interest")

    surface = image.iso_surface(img, ISO_VALUE)
    print("iso-surface triangles:", surface.GetNumberOfPolys())

    r = render.Renderer(offscreen=args.screenshot is not None, title="05 vessel model normal01")
    r.add(render.actor(surface, color=(0.9, 0.2, 0.2)))
    for axis in "xyz":
        r.add_plane_widget(img, axis)
    r.set_camera(position=(-150, -200, 400), focal_point=(125, 130, 140), view_up=(0, 0, 1))
    r.reset_camera()
    if args.screenshot:
        print("saved", r.screenshot(args.screenshot))
        r.close()
    else:
        r.show()


if __name__ == "__main__":
    main()
