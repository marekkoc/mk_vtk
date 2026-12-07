"""
Example 10: branches of a vessel skeleton (``bg01``, a segmented brain vessel tree).

- the skeleton is split into branches: chains of voxels between end points and
  bifurcations (``skeleton.split_branches``);
- short branches (noise of the skeletonisation) are dropped (``--min-length``);
- every remaining branch is drawn as voxel cubes in its own random colour,
  bifurcation voxels in red, the thresholded vessels as a transparent surface,
  and two slice widgets (at the far sides of the volume) show the original image;
- with ``--output-dir`` the branches are saved as text: ``branch x y z`` per voxel.

Needs the files ``bg01/bg01cm_x1.nii``, ``bg01/bg01cm_x1_vef_0o50_1o75q_tho06-sk-lin.nii``
and ``bg01/bg01cm_x1_vef_0o50_1o75q_tho14.nii.gz`` (not in the repository). They are
looked for in ``--data-dir`` if given, otherwise in the ``MK_VTK_DATA`` environment
variable and then ``data_local/`` in the repository.

Run:
    uv run python examples/10_skeleton_branches.py                    # interactive window
    uv run python examples/10_skeleton_branches.py --screenshot a.png # offscreen image
    uv run python examples/10_skeleton_branches.py --min-length 15 --output-dir out

Based on: examples/legacy/test_mkSkeletonBranchAnalyzer.py

Created: 2019.07.14
Updated: 2026.12.07
"""

import argparse
import os
import sys
from pathlib import Path

import numpy as np

from mk_vtk import image, io_numpy, render, skeleton, sources

DATA = {
    "image": Path("bg01") / "bg01cm_x1.nii",
    "skeleton": Path("bg01") / "bg01cm_x1_vef_0o50_1o75q_tho06-sk-lin.nii",
    "vessels": Path("bg01") / "bg01cm_x1_vef_0o50_1o75q_tho14.nii.gz",
}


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
    parser.add_argument("--min-length", type=int, default=6,
                        help="keep branches with at least this many voxels (default: 6)")
    parser.add_argument("--screenshot", type=Path, help="save a PNG instead of opening a window")
    parser.add_argument("--output-dir", type=Path, help="save the branches here (.txt)")
    args = parser.parse_args()

    folder = find_data(args.data_dir)
    data, affine = io_numpy.load(folder / DATA["image"], with_affine=True)
    spacing = np.abs(np.diag(affine)[:3])  # voxel size (mm); the axes are not rotated here
    skel = io_numpy.load(folder / DATA["skeleton"])
    vessels = io_numpy.load(folder / DATA["vessels"]) > 0
    print(f"image {data.shape}, voxel {np.round(spacing, 3)} mm")

    sa = skeleton.SkeletonAnalyzer(skel)
    print(sa)
    branches = skeleton.split_branches(skel)
    kept = [b for b in branches if len(b) >= args.min_length]
    print(f"branches: {len(branches)}, with >= {args.min_length} voxels: {len(kept)} "
          f"({sum(map(len, kept))} of {sa.voxel_count} skeleton voxels)")
    print("longest:", [len(b) for b in kept[:10]])

    if args.output_dir:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        rows = np.concatenate([np.column_stack((np.full(len(b), k), b))
                               for k, b in enumerate(kept, start=1)])
        out = args.output_dir / "bg01_branches.txt"
        np.savetxt(out, rows, fmt="%d", header="branch x y z (voxel indices; branch 1 is the longest)")
        print("saved", out)

    rng = np.random.default_rng(0)
    r = render.Renderer(offscreen=args.screenshot is not None, title="10 skeleton branches")
    for b in kept:
        r.add(render.actor(sources.cubes_at_points(b * spacing, size=spacing),
                           color=rng.uniform(0.2, 1.0, 3)))
    r.add(render.actor(sources.cubes_at_points(sa.bifurcations * spacing, size=spacing),
                       color=(1.0, 0.0, 0.0)),
          render.actor(sources.voxel_surface(vessels, spacing=spacing),
                       color=(0.9, 0.9, 0.9), opacity=0.25))
    img = image.from_numpy(data, spacing=spacing)
    r.add_plane_widget(img, "x").SetSliceIndex(0)  # behind the vessels, seen from +x
    r.add_plane_widget(img, "y").SetSliceIndex(data.shape[1] - 1)
    centre = (np.array(data.shape) - 1) * spacing / 2
    r.set_camera(position=centre + (120, -50, 40), focal_point=centre, view_up=(0, 0, 1))
    r.reset_camera()
    r.camera.Zoom(1.1)
    if args.screenshot:
        print("saved", r.screenshot(args.screenshot))
        r.close()
    else:
        r.show()


if __name__ == "__main__":
    main()
