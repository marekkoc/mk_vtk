"""
Example 11: vessel centrelines with tangent vectors (``bg01``, segmented brain vessels).

The skeleton of the vessels is split into branches (``skeleton.split_branches``,
as in example 10) and the ``--branches`` longest ones are kept (branches of
one voxel have no direction and are skipped). For each of them:

- the skeleton voxels are drawn as semi-transparent cubes, one colour per branch;
- the voxel chain is smoothed into a centreline (``curves.smooth``, moving average
  over ``--smooth`` points), drawn as a white line;
- the unit tangent vectors of the centreline (``curves.tangents``) are drawn as
  yellow arrows at every ``--arrow-step``-th point (switch off with ``--no-arrows``);
- with ``--output-dir`` the centreline is saved as ``bg01_branch_K_centreline.vtp``
  (polyline with the tangents as point vectors), e.g. for ParaView or vtk.js.

The thresholded vessels are shown as a transparent grey surface. All coordinates
are in millimetres (voxel indices times the voxel size).

Needs the files ``bg01/bg01cm_x1_vef_0o50_1o75q_tho06-sk-lin.nii`` (skeleton) and
``bg01/bg01cm_x1_vef_0o50_1o75q_tho14.nii.gz`` (vessels), not in the repository.
They are looked for in ``--data-dir`` if given, otherwise in the ``MK_VTK_DATA``
environment variable and then ``data_local/`` in the repository.

Run:
    uv run python examples/11_vessel_centerlines.py                    # interactive window
    uv run python examples/11_vessel_centerlines.py --screenshot a.png # offscreen image
    uv run python examples/11_vessel_centerlines.py --branches 4 --no-arrows --output-dir out

Based on: examples/legacy/test_szkielet_viewer.py,
examples/legacy/test_TangentVersors-frame.py

Created: 2018.06.20
Updated: 2026.12.08
"""

import argparse
import os
import sys
from pathlib import Path

import numpy as np
from vtkmodules.util.numpy_support import numpy_to_vtk

from mk_vtk import curves, io_numpy, mesh_io, render, skeleton, sources

DATA = {
    "skeleton": Path("bg01") / "bg01cm_x1_vef_0o50_1o75q_tho06-sk-lin.nii",
    "vessels": Path("bg01") / "bg01cm_x1_vef_0o50_1o75q_tho14.nii.gz",
}
COLORS = [(0.1, 0.9, 0.1), (0.2, 0.4, 1.0), (1.0, 0.5, 0.0), (0.9, 0.2, 0.9)]


def find_data(data_dir):
    """Return the folder that holds all DATA files or exit with a message saying where it was looked for."""
    if data_dir:  # an explicit folder is the only place looked at
        candidates = [data_dir]
    else:
        candidates = [os.environ.get("MK_VTK_DATA"),
                      Path(__file__).resolve().parents[1] / "data_local"]
    for d in candidates:
        if d and all((Path(d) / f).is_file() for f in DATA.values()):
            return Path(d)
    tried = [str(Path(d) / f) for d in candidates if d for f in DATA.values()]
    sys.exit("Data file not found. Tried:\n  " + "\n  ".join(tried)
             + "\nGive the data folder with --data-dir or MK_VTK_DATA.")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--data-dir", type=Path, help="folder that contains bg01/")
    parser.add_argument("--branches", type=int, default=2,
                        help="how many of the longest branches to show (default: 2)")
    parser.add_argument("--smooth", type=int, default=5,
                        help="moving-average window in points, odd (default: 5)")
    parser.add_argument("--no-arrows", action="store_true", help="do not draw the tangent vectors")
    parser.add_argument("--arrow-scale", type=float, default=3.0,
                        help="arrow length in mm (default: 3)")
    parser.add_argument("--arrow-step", type=int, default=3,
                        help="draw an arrow at every n-th point (default: 3)")
    parser.add_argument("--screenshot", type=Path, help="save a PNG instead of opening a window")
    parser.add_argument("--output-dir", type=Path, help="save the centrelines here (.vtp)")
    args = parser.parse_args()
    if args.branches < 1:
        parser.error("--branches must be >= 1")
    if args.smooth < 1 or args.smooth % 2 == 0:
        parser.error("--smooth must be an odd number >= 1")
    if args.arrow_step < 1:
        parser.error("--arrow-step must be >= 1")

    folder = find_data(args.data_dir)
    skel, affine = io_numpy.load(folder / DATA["skeleton"], with_affine=True)
    spacing = np.abs(np.diag(affine)[:3])  # voxel size (mm); the axes are not rotated here
    vessels = io_numpy.load(folder / DATA["vessels"]) > 0
    # one-voxel branches (e.g. isolated voxels) have no tangent: skip them
    branches = [b for b in skeleton.split_branches(skel) if len(b) >= 2][:args.branches]

    r = render.Renderer(offscreen=args.screenshot is not None, title="11 vessel centrelines")
    all_centres = []
    for k, voxels in enumerate(branches, start=1):
        points = voxels * spacing
        centres = curves.smooth(points, window=args.smooth)
        tangents = curves.tangents(centres)
        length = np.linalg.norm(np.diff(centres, axis=0), axis=1).sum()
        print(f"branch {k}: {len(voxels)} voxels, centreline length {length:.1f} mm")
        line = sources.polyline(centres)
        r.add(render.actor(sources.cubes_at_points(points, size=spacing),
                           color=COLORS[(k - 1) % len(COLORS)], opacity=0.3),
              render.actor(line, color=(1.0, 1.0, 1.0), line_width=2))
        if args.output_dir:
            args.output_dir.mkdir(parents=True, exist_ok=True)
            vectors = numpy_to_vtk(np.ascontiguousarray(tangents), deep=True)
            vectors.SetName("tangent")
            line.GetPointData().SetVectors(vectors)
            out = args.output_dir / f"bg01_branch_{k}_centreline.vtp"
            mesh_io.write_vtp(line, out)
            print("saved", out)
        if not args.no_arrows:
            r.add(render.arrows(centres[::args.arrow_step], tangents[::args.arrow_step],
                                scale=args.arrow_scale))
        all_centres.append(centres)

    r.add(render.actor(sources.voxel_surface(vessels, spacing=spacing),
                       color=(0.9, 0.9, 0.9), opacity=0.15))

    pts = np.concatenate(all_centres)
    centre = (pts.min(axis=0) + pts.max(axis=0)) / 2
    size = np.linalg.norm(pts.max(axis=0) - pts.min(axis=0))  # fit the centrelines in view
    direction = np.array([1.0, -1.0, 0.3]) / np.linalg.norm([1.0, -1.0, 0.3])
    r.set_camera(position=centre + 2.5 * size * direction, focal_point=centre, view_up=(0, 0, 1))
    if args.screenshot:
        print("saved", r.screenshot(args.screenshot))
        r.close()
    else:
        r.show()


if __name__ == "__main__":
    main()
