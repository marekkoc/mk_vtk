"""
Example 04: quick 2D looks at a 3D volume with matplotlib - maximum intensity
projections (MIP) and a slice viewer.

The volume is the synthetic ball with two tubes from ``mk_vtk.synthetic``,
with anisotropic voxels (0.5 x 0.5 x 1.0 mm); ``spacing`` keeps the shapes round.

Run:
    uv run python examples/04_mip_and_slices.py                    # MIP and slice windows
    uv run python examples/04_mip_and_slices.py --screenshot a.png # save the MIP figure

In the slice window use the mouse wheel or the slider to change the slice.

Based on: legacy/mklib_viewers/mkViewer3_3mips.py, legacy/mklib_viewers/mkViewer2A.py

Created: 2019.05.28
Updated: 2026.12.07
"""

import argparse
from pathlib import Path

from mk_vtk import synthetic

SPACING = (0.5, 0.5, 1.0)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("--screenshot", type=Path, help="save the MIP figure instead of opening windows")
    parser.add_argument("--output-dir", type=Path, help="not used (kept for a common interface)")
    args = parser.parse_args()

    if args.screenshot:
        import matplotlib
        matplotlib.use("Agg")  # no window
    import matplotlib.pyplot as plt

    from mk_vtk import viewers

    vol = synthetic.ball_and_tubes(spacing=SPACING)
    fig = viewers.mip(vol, title="Synthetic volume: MIPs", spacing=SPACING)
    if args.screenshot:
        fig.savefig(args.screenshot, dpi=100)
        print("saved", args.screenshot)
        return

    viewer = viewers.SliceViewer(vol, axis="z", title="Synthetic volume", spacing=SPACING)
    print("slice viewer: mouse wheel or slider; close the windows to finish")
    plt.show()  # shows both figures; ``viewer`` must stay referenced until here
    del viewer


if __name__ == "__main__":
    main()
