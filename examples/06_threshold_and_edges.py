"""
Example 06: thresholding and edge detection of an MR volume (T2 TSE of a
3D-printed phantom in fluid, NIfTI).

The threshold gives a binary mask of the bright fluid; the edge map is the
gradient magnitude of the Gaussian-smoothed volume. One slice of the original,
the mask and the edges is shown side by side.

Needs the data file ``t2_tse/t2_tse_tra_2mm.nii.gz`` (not in the repository).
It is looked for in ``--data-dir`` if given, otherwise in the ``MK_VTK_DATA``
environment variable and then ``data_local/`` in the repository.

Run:
    uv run python examples/06_threshold_and_edges.py                      # figure window
    uv run python examples/06_threshold_and_edges.py --screenshot a.png   # save the figure
    uv run python examples/06_threshold_and_edges.py --output-dir out     # also save mask and edges (.nii.gz)
    uv run python examples/06_threshold_and_edges.py --threshold 1500 --sigma 2 --slice 40

Based on: examples/legacy/test_mklib_threshold.py, examples/legacy/test_mklib_edgeExtractor.py

Created: 2018.05.03
Updated: 2026.12.07
"""

import argparse
import os
import sys
from pathlib import Path

from mk_vtk import image

DATA_FILE = Path("t2_tse") / "t2_tse_tra_2mm.nii.gz"
THRESHOLD = 1000  # between background (~0) and fluid (~2000-2600)
SIGMA = 1.0       # Gaussian smoothing before the gradient, in voxels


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
    parser.add_argument("--data-dir", type=Path, help="folder that contains t2_tse/")
    parser.add_argument("--threshold", type=float, default=THRESHOLD, help="voxels >= this are in the mask")
    parser.add_argument("--sigma", type=float, default=SIGMA, help="smoothing before the gradient (voxels)")
    parser.add_argument("--slice", type=int, help="z slice to show (default: middle)")
    parser.add_argument("--screenshot", type=Path, help="save the figure instead of opening a window")
    parser.add_argument("--output-dir", type=Path, help="save the mask and the edge map here (.nii.gz)")
    args = parser.parse_args()

    if args.screenshot:
        import matplotlib
        matplotlib.use("Agg")  # no window
    import matplotlib.pyplot as plt

    path = find_data(args.data_dir)
    print("reading", path)
    img, reader = image.read_nifti(path, with_reader=True)
    image.print_info(img, path.name)

    mask = image.threshold_upper(img, args.threshold, in_value=1, out_value=0)
    edges = image.gradient_magnitude(img, sigma=args.sigma)

    vol, m, e = (image.to_numpy(x) for x in (img, mask, edges))
    print(f"mask: {int(m.sum())} of {m.size} voxels ({100 * m.mean():.1f}%) >= {args.threshold:g}")
    print(f"edges: max gradient {e.max():.1f} per mm")

    if args.output_dir:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        for name, data in (("mask", mask), ("edges", edges)):
            out = args.output_dir / f"t2_tse_tra_2mm_{name}.nii.gz"
            image.write_nifti(data, out, header_from=reader)
            print("saved", out)

    z = vol.shape[2] // 2 if args.slice is None else args.slice
    if not 0 <= z < vol.shape[2]:
        sys.exit(f"--slice must be in 0..{vol.shape[2] - 1}, got {z}")
    sx, sy, _ = img.GetSpacing()
    fig, axs = plt.subplots(1, 3, figsize=(15, 5.5))
    panels = ((vol, "T2 TSE"), (m, f"mask (>= {args.threshold:g})"), (e, f"edges (sigma = {args.sigma:g})"))
    for ax, (data, title) in zip(axs, panels):
        ax.imshow(data[:, :, z].T, origin="lower", cmap="gray", aspect=sy / sx)
        ax.set_title(title)
        ax.set_xlabel("x")
        ax.set_ylabel("y")
    fig.suptitle(f"{path.name}, slice z = {z}")
    fig.tight_layout()

    if args.screenshot:
        fig.savefig(args.screenshot, dpi=100)
        print("saved", args.screenshot)
    else:
        plt.show()


if __name__ == "__main__":
    main()
