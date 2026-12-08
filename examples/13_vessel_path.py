"""
Example 13: one path of connected branches (37 -> 48) in a vessel tree model.

``vtree_tra_con-br37-48.npy`` describes 12 branches, each the child of the previous
one, found in the thick part of the ``normal01`` tree (segments with radius >= 2
voxels, ``vtree_tra.ves``). One row per branch; the columns used here are:

- 0, 1, 2: branch number, parent branch, child branch (0: none);
- 10-12, 13-15: start and end point (sub-voxel, x y z, voxels of the 256^3 image);
- last: radius (voxels).

The path is drawn as tubes, one colour per branch, with the branch numbers at the
middle of the branches, on top of the thick tree as transparent grey tubes. The
tree from the ``.ves`` file is converted to voxels as in example 12; the start
points of the path lie exactly on its segments. With ``--output-dir`` the path is
saved as ``.vtp`` (point arrays "radius" and "values" = branch number).

Needs the files ``normal01/normal01_4000_036.ves`` (sets the scale),
``normal01/vtree_tra.ves`` and ``normal01/vtree_tra_con-br37-48.npy`` (not in the
repository). They are looked for in ``--data-dir`` if given, otherwise in the
``MK_VTK_DATA`` environment variable and then ``data_local/`` in the repository.

Run:
    uv run python examples/13_vessel_path.py                     # interactive window
    uv run python examples/13_vessel_path.py --screenshot a.png  # offscreen image
    uv run python examples/13_vessel_path.py --output-dir out

Based on: examples/legacy/test_mklib_ves_viewer.py,
examples/legacy/test_mklib_ves_viewer-branch37_colors.py (they swap x and z,
which does not match the tree)

Created: 2019.01.18
Updated: 2026.12.08
"""

import argparse
import os
import sys
from pathlib import Path

import numpy as np

from mk_vtk import io_numpy, mesh_io, render, sources

DATA = {
    "full": Path("normal01") / "normal01_4000_036.ves",
    "thick": Path("normal01") / "vtree_tra.ves",
    "path": Path("normal01") / "vtree_tra_con-br37-48.npy",
}
IMAGE_SIZE = 256  # voxels per side of the simulated image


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


def scene_voxel(full_tree):
    """Return (shift, voxel size) that map tree coordinates (m) to voxels: (xyz + shift) / voxel."""
    scene = 2 * (np.abs(full_tree[:, :6]).max() + 2 * full_tree[:, 6].max())
    return scene / 2, scene / IMAGE_SIZE


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--data-dir", type=Path, help="folder that contains normal01/")
    parser.add_argument("--screenshot", type=Path, help="save a PNG instead of opening a window")
    parser.add_argument("--output-dir", type=Path, help="save the path here (.vtp)")
    args = parser.parse_args()

    folder = find_data(args.data_dir)
    shift, voxel = scene_voxel(io_numpy.load(folder / DATA["full"]))
    thick = io_numpy.load(folder / DATA["thick"])
    tree = sources.tubes((thick[:, 0:3] + shift) / voxel, (thick[:, 3:6] + shift) / voxel,
                         thick[:, 6] / voxel, sides=16, joints=False)  # no spheres: cleaner when transparent

    path = io_numpy.load(folder / DATA["path"])
    branch, starts, ends, radii = path[:, 0].astype(int), path[:, 10:13], path[:, 13:16], path[:, -1]
    lengths = np.linalg.norm(ends - starts, axis=1)
    print("branch parent child  length  radius  (voxels)")
    for b, (p, c), length, rad in zip(branch, path[:, 1:3].astype(int), lengths, radii):
        print(f"{b:6d} {p:6d} {c:5d} {length:7.2f} {rad:7.2f}")
    gap = np.abs((thick[:, None, 0:3] + shift) / voxel - starts[None]).sum(axis=2).min(axis=0)
    print(f"largest distance of a path start point from a tree segment start: {gap.max():.1e} voxels")

    # one colour per branch: random values per branch, coloured through the lookup table
    colour_ids = np.random.default_rng(1).permutation(len(path))
    tubes = sources.tubes(starts, ends, radii * 1.05, sides=24, values=colour_ids)
    middles = sources.points((starts + ends) / 2)

    if args.output_dir:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        out = args.output_dir / "path_br37-48.vtp"
        mesh_io.write_vtp(sources.tubes(starts, ends, radii, values=branch), out)
        print("saved", out)

    r = render.Renderer(offscreen=args.screenshot is not None, title="13 vessel path")
    r.add(render.actor(tree, color=(0.8, 0.8, 0.8), opacity=0.25),
          render.actor(tubes, scalars=True),
          render.labels(middles, values=branch))
    pts = np.vstack((starts, ends))
    centre = (pts.min(axis=0) + pts.max(axis=0)) / 2
    r.set_camera(position=centre + (-60, -120, 160), focal_point=centre, view_up=(0, 0, 1))
    r.reset_camera()
    r.camera.Zoom(1.4)
    if args.screenshot:
        print("saved", r.screenshot(args.screenshot))
        r.close()
    else:
        r.show()


if __name__ == "__main__":
    main()
