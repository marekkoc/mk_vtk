"""
Example 07: resampling an anisotropic MR volume to isotropic voxels, comparing
nearest-neighbour, linear and cubic interpolation.

The T2 TSE scan of a 3D-printed phantom has 0.33 x 0.33 mm pixels but 2.2 mm
slices. An x-z cut through the middle of the volume shows the thick slices in
the original and how each interpolation method fills the gaps.

Needs the data file ``t2_tse/t2_tse_tra_2mm.nii.gz`` (not in the repository).
It is looked for in ``--data-dir`` if given, otherwise in the ``MK_VTK_DATA``
environment variable and then ``data_local/`` in the repository.

Run:
    uv run python examples/07_resample_isotropic.py                     # figure window
    uv run python examples/07_resample_isotropic.py --screenshot a.png  # save the figure
    uv run python examples/07_resample_isotropic.py --spacing 0.5 --output-dir out --method linear

Based on: examples/legacy/test_mklib_dicomResampleImage.py (there on a DICOM series)

Created: 2018.05.01
Updated: 2026.12.07
"""

import argparse
import os
import sys
from pathlib import Path

from mk_vtk import image

DATA_FILE = Path("t2_tse") / "t2_tse_tra_2mm.nii.gz"
METHODS = ("nearest", "linear", "cubic")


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
    parser.add_argument("--spacing", type=float, help="isotropic voxel size in mm (default: in-plane pixel size)")
    parser.add_argument("--method", choices=METHODS, default="cubic", help="interpolation of the saved volume")
    parser.add_argument("--screenshot", type=Path, help="save the figure instead of opening a window")
    parser.add_argument("--output-dir", type=Path, help="save the resampled volume here (.nii.gz)")
    args = parser.parse_args()

    if args.screenshot:
        import matplotlib
        matplotlib.use("Agg")  # no window
    import matplotlib.pyplot as plt

    path = find_data(args.data_dir)
    print("reading", path)
    img = image.read_nifti(path)
    image.print_info(img, path.name)

    sp = args.spacing or img.GetSpacing()[0]
    if sp <= 0:
        sys.exit(f"--spacing must be positive, got {sp}")
    resampled = {}
    for method in METHODS:
        resampled[method] = image.resample(img, spacing=(sp, sp, sp), method=method)
        print(f"{method:8s}: dimensions {resampled[method].GetDimensions()}, spacing {sp:.3f} mm")

    if args.output_dir:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        out = args.output_dir / f"t2_tse_tra_{sp:.2f}mm_{args.method}.nii.gz"
        image.write_nifti(resampled[args.method], out)  # no header_from: the spacing has changed
        print("saved", out)

    # x-z cut through the middle of the volume, the same physical position in all panels;
    # axes in mm and one grey scale (cubic interpolation overshoots below 0)
    sx, sy, sz = img.GetSpacing()
    vol = image.to_numpy(img)
    y_mm = (vol.shape[1] // 2) * sy
    panels = [(vol[:, vol.shape[1] // 2, :], (sx, sz), f"original ({sx:.2f} x {sz:.2f} mm)")]
    for method in METHODS:
        v = image.to_numpy(resampled[method])
        panels.append((v[:, round(y_mm / sp), :], (sp, sp), f"{method} ({sp:.2f} mm)"))

    fig, axs = plt.subplots(1, 4, figsize=(18, 5))
    for ax, (cut, (dx, dz), title) in zip(axs, panels):
        extent = (-dx / 2, (cut.shape[0] - 0.5) * dx, -dz / 2, (cut.shape[1] - 0.5) * dz)
        ax.imshow(cut.T, origin="lower", cmap="gray", extent=extent, interpolation="nearest",
                  vmin=vol.min(), vmax=vol.max())
        ax.set_title(title)
        ax.set_xlabel("x [mm]")
        ax.set_ylabel("z [mm]")
    fig.suptitle(f"{path.name}: x-z cut at y = {y_mm:.1f} mm")
    fig.tight_layout()

    if args.screenshot:
        fig.savefig(args.screenshot, dpi=100)
        print("saved", args.screenshot)
    else:
        plt.show()


if __name__ == "__main__":
    main()
