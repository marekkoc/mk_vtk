# mk_vtk

Python helpers on top of [VTK 9](https://vtk.org/) for 3D medical images, surfaces
and vessel skeletons: read and write images and meshes, convert between VTK and numpy,
build simple geometry, show it in a window (or save a screenshot off-screen), and
analyse voxel skeletons of vessel trees.

Created: 2025-04-26 · Updated: 2026-12-10

<p>
<img src="docs/img/02_synthetic_volume.png" width="32%" alt="synthetic volume with slice planes">
<img src="docs/img/05_vessel_model_normal01.png" width="32%" alt="vessel tree model">
<img src="docs/img/10_skeleton_branches.png" width="32%" alt="branches of a vessel skeleton">
</p>

## Modules

| Module | What it does |
|---|---|
| `mk_vtk.image` | 3D images (`vtkImageData`): NIfTI, DICOM, RAW, `.vtk`, `.vti`; numpy conversion; VOI, resampling, threshold, edges, iso-surface |
| `mk_vtk.io_numpy` | images and arrays straight to numpy: NIfTI, `.npy`, `.raw`, `.mat`, `.ves` |
| `mk_vtk.mesh_io` | surfaces (`vtkPolyData`): `.stl`, `.vtk`, `.vtp` |
| `mk_vtk.polydata` | surface editing: triangulate, clean, colours, edges, outline, append |
| `mk_vtk.sources` | geometry from numbers: points, polylines, meshes, cubes, spheres, tubes, voxel surfaces |
| `mk_vtk.synthetic` | synthetic test data: a ball with tubes, a skeleton tree, a helix |
| `mk_vtk.render` | a window (`Renderer`), actors, spheres, arrows, axes, labels, slice widgets, screenshots |
| `mk_vtk.viewers` | quick 2D looks with matplotlib: MIP, slice viewer |
| `mk_vtk.skeleton` | voxel skeletons: branch count, end points, bifurcations, branches |
| `mk_vtk.labeling` | connected components: label, sizes, keep largest, remove small |
| `mk_vtk.curves` | 3D curves: tangent vectors |

Arrays use **(x, y, z)** axis order, the same as `vtkImageData.GetDimensions()`.

## Installation

Python ≥ 3.10 and VTK 9. With [uv](https://docs.astral.sh/uv/) (recommended):

```bash
git clone https://github.com/marekkoc/mk_vtk.git
cd mk_vtk
uv sync --extra full
uv run python examples/01_shapes_and_colors.py
```

Or with a standard virtual environment:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[full]" pytest
```

The core needs only `vtk` and `numpy`; the `full` extra adds `nibabel`, `matplotlib` and `scipy`.

## Quick start

```python
from mk_vtk import image, render, synthetic

spacing = (0.5, 0.5, 1.0)                              # voxel size in mm
vol = synthetic.ball_and_tubes(spacing=spacing)        # numpy array (x, y, z)
img = image.from_numpy(vol, spacing=spacing)           # vtkImageData
surface = image.iso_surface(img, 100)                  # vtkPolyData

r = render.Renderer(title="quick start")
r.add(render.actor(surface, color=(0.9, 0.3, 0.3)), render.axes(scale=10))
r.add_plane_widget(img, "z")
r.reset_camera()
r.show()              # or, without a display: render.Renderer(offscreen=True) ... r.screenshot("a.png")
```

## Examples

Each script in [`examples/`](examples) runs on its own: without options it opens a window,
`--screenshot a.png` saves an image instead, `--help` lists the options.
The [tutorial](docs/tutorial.md) walks through all of them.

| | Example | Shows | Data |
|---|---|---|---|
| <img src="docs/img/01_shapes_and_colors.png" width="120"> | [`01_shapes_and_colors.py`](examples/01_shapes_and_colors.py) | shapes, cell and point colours, labels, saving `.stl`/`.vtk`/`.vtp` | – |
| <img src="docs/img/02_synthetic_volume.png" width="120"> | [`02_synthetic_volume.py`](examples/02_synthetic_volume.py) | numpy → VTK, threshold, VOI, iso-surface, slice widgets, NIfTI/`.vti` | – |
| <img src="docs/img/03_voxel_skeleton.png" width="120"> | [`03_voxel_skeleton.py`](examples/03_voxel_skeleton.py) | skeleton end points and bifurcations, voxel surface to STL | – |
| <img src="docs/img/04_mip_and_slices.png" width="120"> | [`04_mip_and_slices.py`](examples/04_mip_and_slices.py) | MIP and a slice viewer (matplotlib) | – |
| <img src="docs/img/05_vessel_model_normal01.png" width="120"> | [`05_vessel_model_normal01.py`](examples/05_vessel_model_normal01.py) | RAW volume of a vessel tree model, VOI, iso-surface | `normal01` |
| <img src="docs/img/06_threshold_and_edges.png" width="120"> | [`06_threshold_and_edges.py`](examples/06_threshold_and_edges.py) | threshold and gradient-magnitude edges of an MR volume | `t2_tse` |
| <img src="docs/img/07_resample_isotropic.png" width="120"> | [`07_resample_isotropic.py`](examples/07_resample_isotropic.py) | resampling to isotropic voxels: nearest, linear, cubic | `t2_tse` |
| <img src="docs/img/08_voxel_grid.png" width="120"> | [`08_voxel_grid.py`](examples/08_voxel_grid.py) | the voxel grid drawn box by box | `t2_tse` |
| <img src="docs/img/09_tangent_vectors.png" width="120"> | [`09_tangent_vectors.py`](examples/09_tangent_vectors.py) | tangent vectors along a 3D curve, arrows, triangle strip | – |
| <img src="docs/img/10_skeleton_branches.png" width="120"> | [`10_skeleton_branches.py`](examples/10_skeleton_branches.py) | branches of a real vessel skeleton | `bg01` |
| <img src="docs/img/11_vessel_centerlines.png" width="120"> | [`11_vessel_centerlines.py`](examples/11_vessel_centerlines.py) | smoothed vessel centrelines with tangent vectors on segmented brain vessels, export to `.vtp` | `bg01` |
| <img src="docs/img/12_ves_vessel_tree.png" width="120"> | [`12_ves_vessel_tree.py`](examples/12_ves_vessel_tree.py) | a vessel tree model from a `.ves` file as tubes coloured by radius, export to `.vtp`/`.stl` | `normal01` |
| <img src="docs/img/13_vessel_path.png" width="120"> | [`13_vessel_path.py`](examples/13_vessel_path.py) | a path of connected branches in the tree, one colour per branch, branch numbers as labels | `normal01` |

## Data

Examples 01–04 and 09 generate their own data. Examples 05–08 and 10–13 need data files
that are not in the repository; they are looked for in the folder given with `--data-dir`,
then in the `MK_VTK_DATA` environment variable, then in `data_local/`. A download script
for public sample data is planned. The repository never contains patient data.

## Tests

```bash
uv run pytest
```

The tests cover the library and run every example off-screen (examples without their
data are skipped). `tests/test_api_docs.py` checks that [docs/api.md](docs/api.md)
matches the docstrings; regenerate it with `uv run python scripts/make_api_docs.py`.

## Documentation

- [docs/tutorial.md](docs/tutorial.md): step-by-step tutorial along the examples;
- [docs/api.md](docs/api.md): all functions and classes, generated from the docstrings;
- in a terminal: `uv run python -m pydoc mk_vtk.image`, or `help(...)` in Python;
- [VISION.md](VISION.md): goals, scope and roadmap of the project.

## Repository layout

```
mk_vtk/        the library
examples/      runnable examples 01-13; examples/legacy/: the original scripts (2018-2019)
tests/         pytest tests
docs/          tutorial, API reference, screenshots
scripts/       helper scripts (API reference generator)
legacy/        the original library code (2018-2019), kept for reference; not maintained
```

## Viewing in the browser

[mk-viewer3d](https://github.com/marekkoc/mk-viewer3d) ([live demo](https://marekkoc.github.io/mk-viewer3d/))
shows the files written by mk_vtk (`.vtp`, `.vti`, NIfTI, `.stl`, `.ves`) and the 3D scenes of examples
03, 05 and 09–13 in a web browser, with nothing to install.

## Related work

The library grew out of research on the analysis and visualisation of blood vessel
networks in 3D medical images (vessel modelling, segmentation, skeletons, 3D texture
analysis). A list of related publications will be added here; until then see
[Google Scholar](https://scholar.google.com/citations?user=DPMBHOkAAAAJ) and
[ORCID](https://orcid.org/0000-0001-7088-4823).

## Licence

[BSD 3-Clause](LICENSE): free to use, change and share, also in research and
teaching; keep the copyright notice and do not use the author's name to promote
derived products.

## Acknowledgements

The library grew out of research projects with prof. Andrzej Materka
(Lodz University of Technology), co-author of the related publications.

## Author

Marek Kociński — [github.com/marekkoc](https://github.com/marekkoc) · [marekkoc.github.io](https://marekkoc.github.io)
