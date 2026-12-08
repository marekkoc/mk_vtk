"""
Example 03: analysis of a voxel skeleton of a small synthetic vessel tree.

- a one-voxel-thick tree (trunk and branches) is drawn into a 3D array;
- ``SkeletonAnalyzer`` finds end points (1 branch), branch voxels
  (2 branches) and bifurcations (3+ branches meeting at a voxel, 26-connectivity);
- the skeleton is shown as blocky voxels, end points as green spheres and
  bifurcations as red spheres;
- the voxel surface is saved as STL.

Run:
    uv run python examples/03_voxel_skeleton.py                    # interactive window
    uv run python examples/03_voxel_skeleton.py --screenshot a.png # offscreen image

Based on: examples/legacy/test_mkSkeletonAnalyzer.py

Created: 2019.06.28
Updated: 2026.12.08
"""

import argparse
import tempfile
from pathlib import Path

from mk_vtk import mesh_io, render, skeleton, sources, synthetic


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--screenshot", type=Path, help="save a PNG instead of opening a window")
    parser.add_argument("--output-dir", type=Path,
                        default=Path(tempfile.gettempdir()) / "mk_vtk_examples",
                        help="where to save the surface (default: system temp dir)")
    args = parser.parse_args()

    tree = synthetic.tree_skeleton()
    sa = skeleton.SkeletonAnalyzer(tree)
    print(sa)
    print("end points:\n", sa.end_points)
    # Voxels are classified by branch count, so staircase steps are not
    # bifurcations; a thick junction (e.g. a 2x2 core) gives a small cluster.
    print("bifurcation voxels:\n", sa.bifurcations)

    voxels = sources.voxel_surface(tree)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    path = args.output_dir / "tree_voxels.stl"
    mesh_io.write_stl(voxels, path)
    print("saved", path)

    r = render.Renderer(offscreen=args.screenshot is not None, title="03 voxel skeleton")
    r.add(
        render.actor(voxels, color=(0.8, 0.8, 0.8), opacity=0.5),
        render.spheres(sa.end_points, radius=1.2, color=(0.1, 0.8, 0.1)),
        render.spheres(sa.bifurcations, radius=1.2, color=(0.9, 0.1, 0.1)),
    )
    r.set_camera(position=(30, -40, 80), focal_point=(30, 28, 17), view_up=(0, 1, 0))
    r.reset_camera()
    if args.screenshot:
        print("saved", r.screenshot(args.screenshot))
        r.close()
    else:
        r.show()


if __name__ == "__main__":
    main()
