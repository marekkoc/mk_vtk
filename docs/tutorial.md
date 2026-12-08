# mk_vtk tutorial

Created: 2026-12-07 · Updated: 2026-12-08

A step-by-step walk through `mk_vtk` and its example scripts: from a coloured box
to real vessel skeletons and centrelines. Every step names the example that shows it
in full. Snippets that start with `import` are complete programs; the shorter ones
show the key calls of the example.

Full list of functions and classes: [api.md](api.md).

## 1. Environment

You need Python ≥ 3.10 and [uv](https://docs.astral.sh/uv/) (recommended) or plain `venv`.

```bash
git clone https://github.com/marekkoc/mk_vtk.git
cd mk_vtk
uv sync --extra full          # .venv with VTK, numpy, nibabel, matplotlib, scipy, pytest
uv run pytest                 # all tests should pass
uv run python examples/01_shapes_and_colors.py
```

Without uv:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[full]" pytest
python examples/01_shapes_and_colors.py
```

`mk_vtk` itself needs only `vtk` and `numpy`. The `full` extra adds `nibabel`
(NIfTI via numpy), `matplotlib` (2D viewers) and `scipy` (`labeling`, `.mat` files in `io_numpy`).

Every example:

- opens a window when run without options; close the window to finish;
- with `--screenshot file.png` renders off-screen and saves an image instead
  (this also works on a machine without a display);
- prints what it does, and shows all its options with `--help`.

## 2. VTK in a nutshell

Two VTK data types are used everywhere:

| Type | What it holds | Made by |
|---|---|---|
| `vtkImageData` | a regular 3D grid of voxels: dimensions, voxel size (spacing), origin, one value per voxel | `image.read_*`, `image.from_numpy` |
| `vtkPolyData` | a surface or a set of lines: points and cells (triangles, lines, strips) | `mesh_io.read_*`, `sources.*`, `image.iso_surface` |

What you see on the screen is an *actor* (data + colour, opacity, ...) in a *renderer*.
`render.actor()` builds an actor from polydata; `render.Renderer` holds the window.

Conventions in `mk_vtk`:

- numpy arrays of images use **(x, y, z)** axis order, the same as
  `vtkImageData.GetDimensions()`; `image.to_numpy` and `image.from_numpy` convert both ways;
- the voxel size (spacing) is in mm; voxel `(i, j, k)` lies at `origin + (i, j, k) * spacing`;
- point lists are `(N, 3)` numpy arrays.

The smallest complete program: a synthetic volume, its iso-surface and a window.

```python
from mk_vtk import image, render, synthetic

spacing = (0.5, 0.5, 1.0)                              # mm
vol = synthetic.ball_and_tubes(spacing=spacing)        # numpy (x, y, z), uint8
img = image.from_numpy(vol, spacing=spacing)           # vtkImageData
surface = image.iso_surface(img, 100)                  # vtkPolyData

r = render.Renderer(title="ball and tubes")
r.add(render.actor(surface, color=(0.9, 0.3, 0.3)), render.axes(scale=10))
r.reset_camera()
r.show()                      # or: r.screenshot("ball.png"); r.close()
```

## 3. Shapes, colours and saving surfaces — example 01

![example 01](img/01_shapes_and_colors.png)

`sources` builds simple geometry (`cube`, `sphere`, `triangle`, `polyline`, `mesh`),
`polydata` changes it (`triangulate`, `delete_cell`, `clean`, `edges`, `set_colors`),
`mesh_io` saves and reads it (`.stl`, `.vtk`, `.vtp`).

```python
import numpy as np
from mk_vtk import mesh_io, polydata, render, sources

box = polydata.triangulate(sources.cube(size=(1, 2, 1)))
colors = np.random.default_rng(0).integers(0, 256, size=(box.GetNumberOfCells(), 3))
polydata.set_colors(box, colors, on="cells")           # one RGB colour per triangle
mesh_io.write_stl(box, "box.stl")

r = render.Renderer()
r.add(render.actor(box, scalars=True))                 # scalars=True: use the colours
r.show()
```

Run: `uv run python examples/01_shapes_and_colors.py`

## 4. A 3D image: threshold, VOI, iso-surface, slices — example 02

![example 02](img/02_synthetic_volume.png)

The synthetic volume (a ball and two tubes on a noisy background, voxels
0.5 × 0.5 × 1.0 mm) goes through the typical first steps:

```python
mask = image.threshold_upper(img, 100, in_value=1, out_value=0)  # binary mask
voi = image.extract_voi(img, region=(20, 59, 20, 59, 0, 39))     # x0, x1, y0, y1, z0, z1
image.write_nifti(img, "volume.nii.gz")                          # keeps the spacing
image.write_vti(img, "volume.vti")                               # for ParaView or vtk.js
r.add_plane_widget(img, "z")                                     # a slice you can drag
```

In the window, drag the coloured slice planes with the mouse; the keys `x`, `y`, `z`
switch them on and off.

Run: `uv run python examples/02_synthetic_volume.py`

## 5. Quick 2D looks: MIP and a slice viewer — example 04

![example 04](img/04_mip_and_slices.png)

For a fast look at a volume without building a 3D scene, `viewers` uses matplotlib:

```python
from mk_vtk import viewers
viewers.mip(vol, spacing=spacing)                       # three maximum intensity projections
v = viewers.SliceViewer(vol, axis="z", spacing=spacing) # mouse wheel or slider
v.show()
```

Run: `uv run python examples/04_mip_and_slices.py`

## 6. Skeletons: end points and bifurcations — example 03

![example 03](img/03_voxel_skeleton.png)

A vessel centreline is often stored as a one-voxel-thick skeleton. `SkeletonAnalyzer`
counts how many branches meet at every skeleton voxel (`skeleton.branch_count`):
1 is an end point, 2 a voxel inside a branch, 3 or more a bifurcation. Neighbours that
share a face belong to the same branch, so staircase steps are not taken for bifurcations.

```python
from mk_vtk import render, skeleton, sources, synthetic

tree = synthetic.tree_skeleton()                        # numpy (x, y, z), 0/1
sa = skeleton.SkeletonAnalyzer(tree)
print(sa.summary())                                     # {branches: voxel count}

r = render.Renderer()
r.add(render.actor(sources.voxel_surface(tree), color=(0.8, 0.8, 0.8), opacity=0.5),
      render.spheres(sa.end_points, radius=1.2, color=(0.1, 0.8, 0.1)),
      render.spheres(sa.bifurcations, radius=1.2, color=(0.9, 0.1, 0.1)))
r.reset_camera()
r.show()
```

`sources.voxel_surface` turns a binary mask into a closed blocky surface (ready for STL).

Run: `uv run python examples/03_voxel_skeleton.py`

## 7. Curves and tangent vectors — example 09

![example 09](img/09_tangent_vectors.png)

A centreline as an ordered `(N, 3)` point list: `curves.tangents` gives the unit
tangent at every point, `render.arrows` draws vectors, `sources.polyline` the curve.

```python
from mk_vtk import curves, render, sources, synthetic

pts = synthetic.helix(n=20, radius=10, pitch=12, turns=1.5)
t = curves.tangents(pts)

r = render.Renderer()
r.add(render.actor(sources.polyline(pts), color=(1, 1, 1), line_width=2),
      render.arrows(pts, t, scale=4))
r.reset_camera()
r.show()
```

Run: `uv run python examples/09_tangent_vectors.py`

## 8. Real data

The next examples need data files that are not in the repository. Each example looks
for them, in this order, in:

1. the folder given with `--data-dir`,
2. the folder in the `MK_VTK_DATA` environment variable,
3. `data_local/` in the repository.

Without the data the example stops with a message saying where it looked
(and `pytest` skips it). The download of public sample data is planned.

| Example | Data file | What it is |
|---|---|---|
| 05 | `normal01/normal01_4000_036_5_256_N00.raw` | numerical model of a vessel tree, 256³, uint8 |
| 06, 07 | `t2_tse/t2_tse_tra_2mm.nii.gz` | MR (T2 TSE) of a 3D-printed phantom in fluid |
| 08 | `t2_tse/t2_tse_sag_2mm.nii.gz` | the same phantom, sagittal |
| 10 | `bg01/...` (3 files, see the example) | segmented vessels and their skeleton |
| 11 | `bg01/...` (2 files, see the example) | the same vessels: centrelines of the longest branches |
| 12 | `normal01/normal01_4000_036.ves`, `normal01/vtree_tra.ves` | the vessel tree model of example 05 as segments with radii |
| 13 | the two `.ves` files of example 12, `normal01/vtree_tra_con-br37-48.npy` | a path of 12 connected branches in the tree |

```bash
export MK_VTK_DATA=/path/to/data     # or: --data-dir /path/to/data
uv run python examples/05_vessel_model_normal01.py
```

## 9. A vessel tree model from RAW data — example 05

![example 05](img/05_vessel_model_normal01.png)

A headerless RAW file needs its size and type from you; a volume of interest
keeps the iso-surface small.

```python
img = image.read_raw("normal01_4000_036_5_256_N00.raw", extent=(0, 255, 0, 255, 0, 255))
img = image.extract_voi(img, (100, 150, 100, 160, 100, 180))
surface = image.iso_surface(img, 30)
```

Run: `uv run python examples/05_vessel_model_normal01.py` (`--whole` for the whole volume)

## 10. Threshold and edges of an MR volume — example 06

![example 06](img/06_threshold_and_edges.png)

```python
img = image.read_nifti("t2_tse_tra_2mm.nii.gz")
mask = image.threshold_upper(img, 1000, in_value=1, out_value=0)
edges = image.gradient_magnitude(img, sigma=1.0)   # Gaussian smoothing, then |gradient|
```

Run: `uv run python examples/06_threshold_and_edges.py --threshold 1500 --sigma 2`

## 11. Isotropic voxels: nearest, linear, cubic — example 07

![example 07](img/07_resample_isotropic.png)

MR slices are often much thicker than the in-plane pixels (here 0.33 × 0.33 × 2.2 mm).
`image.resample` brings the volume to any voxel size; the figure compares the
interpolation methods on an x-z cut.

```python
iso = image.resample(img, spacing=(0.33, 0.33, 0.33), method="cubic")  # or "linear", "nearest"
```

Run: `uv run python examples/07_resample_isotropic.py --method linear --output-dir out`

## 12. The voxel grid, box by box — example 08

![example 08](img/08_voxel_grid.png)

`sources.cubes_at_points` draws one box per voxel, of the real voxel size and at the
voxel's position in mm, shaded by its value: it makes the anisotropic grid visible.

```python
box = sources.cubes_at_points(coords_mm, size=spacing, values=intensities)
r.add(render.actor(box, scalars=True, edges=True))
```

Run: `uv run python examples/08_voxel_grid.py --region 250 300 220 260 30 32`

## 13. Branches of a vessel skeleton — example 10

![example 10](img/10_skeleton_branches.png)

`skeleton.split_branches` removes the bifurcation voxels and returns every remaining
chain of voxels as one branch, ordered from one end to the other, longest first.
Real skeletons contain many tiny fragments; dropping the short ones leaves the tree.

```python
skel = io_numpy.load("bg01cm_x1_vef_0o50_1o75q_tho06-sk-lin.nii")   # numpy (x, y, z)
branches = skeleton.split_branches(skel)
kept = [b for b in branches if len(b) >= 6]
for b in kept:                                     # one random colour per branch
    r.add(render.actor(sources.cubes_at_points(b * spacing, size=spacing),
                       color=np.random.rand(3)))
```

With `--output-dir` the branches are saved as text, one voxel per line: `branch x y z`.

Run: `uv run python examples/10_skeleton_branches.py --min-length 15 --output-dir out`

## 14. Vessel centrelines with tangents — example 11

![example 11](img/11_vessel_centerlines.png)

The skeleton of example 10 is split into branches and the longest ones are kept.
A chain of skeleton voxels is a staircase; `curves.smooth` (a moving average that keeps
both ends in place) turns it into a smooth centreline, and `curves.tangents` gives the
unit tangent at every point. The voxels are drawn as cubes, the centreline as a line,
every third tangent as an arrow, and the vessels as a transparent surface (all in mm).
Example 09 shows the same arrows on a synthetic curve.

```python
skel, affine = io_numpy.load("bg01cm_x1_vef_0o50_1o75q_tho06-sk-lin.nii", with_affine=True)
spacing = np.abs(np.diag(affine)[:3])                 # voxel size (mm)
voxels = skeleton.split_branches(skel)[0]             # the longest branch, (N, 3)
centres = curves.smooth(voxels * spacing, window=5)
tangents = curves.tangents(centres)
r.add(render.actor(sources.cubes_at_points(voxels * spacing, size=spacing), color=(0.1, 0.9, 0.1), opacity=0.3),
      render.actor(sources.polyline(centres), color=(1, 1, 1), line_width=2),
      render.arrows(centres[::3], tangents[::3], scale=3))
```

With `--output-dir` each centreline is saved as `.vtp`, with the tangents as point vectors.

Run: `uv run python examples/11_vessel_centerlines.py --branches 4 --output-dir out`

## 15. A vessel tree model as tubes — example 12

![example 12](img/12_ves_vessel_tree.png)

A `.ves` file describes a numerical vessel tree segment by segment: start, end and
radius (in metres), one segment per line. `io_numpy.load` reads it as an (N, 7) array.
The example converts metres to voxels of the 256³ image simulated from the tree, so
the tubes lie on the vessels of the RAW volume of example 05. `sources.tubes` turns
all segments into one surface, with spheres at the joints and the radius as point
scalars, ready for colouring:

```python
ves = io_numpy.load("normal01_4000_036.ves")        # (7999, 7): x1 y1 z1 x2 y2 z2 r
tree = sources.tubes(ves[:, 0:3], ves[:, 3:6], ves[:, 6], sides=8)
r.add(render.actor(tree, scalars=True))             # coloured by radius
```

`--colors random` gives every segment its own colour (`values=` of `sources.tubes`),
`--file vtree_tra` shows only the 49 segments with radius ≥ 2 voxels (the thick
part of the tree), and `--output-dir` saves the tubes as `.vtp` and `.stl`.

Run: `uv run python examples/12_ves_vessel_tree.py --file vtree_tra --colors random`

## 16. A path of branches with labels — example 13

![example 13](img/13_vessel_path.png)

Twelve connected branches (37 → 48, each the child of the previous one) of the thick
part of the tree, stored as a table: one row per branch with its number, parent,
child, start and end points (voxels) and radius. The path is drawn as tubes, one
colour per branch, on top of the transparent tree, and `render.labels` writes the
branch numbers at the middle points:

```python
path = io_numpy.load("vtree_tra_con-br37-48.npy")     # (12, 20)
branch, starts, ends, radii = path[:, 0].astype(int), path[:, 10:13], path[:, 13:16], path[:, -1]
r.add(render.actor(sources.tubes(starts, ends, radii, values=np.arange(12)), scalars=True),
      render.labels(sources.points((starts + ends) / 2), values=branch))
```

Run: `uv run python examples/13_vessel_path.py --output-dir out`

## 17. Exporting for the browser

`.vti` (images) and `.vtp` (surfaces, lines) are VTK XML files that ParaView and
browser libraries such as [vtk.js](https://kitware.github.io/vtk-js/) can open:

```python
image.write_vti(img, "volume.vti")
mesh_io.write_vtp(surface, "surface.vtp")
```

## 18. Getting help

- `uv run python examples/NN_name.py --help`: options of an example;
- `uv run python -m pydoc mk_vtk.image`: documentation of a module in the terminal
  (or `help(image.resample)` in Python);
- [api.md](api.md): all functions and classes on one page.
