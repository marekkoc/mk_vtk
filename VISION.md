# mk_vtk — Vision

Created: 2026-12-07 · Updated: 2026-12-08

This document describes what `mk_vtk` is, who it is for, what it will and will not do,
and the rules the repository follows.

## 1. Purpose

`mk_vtk` is a small Python library of helpers built on top of **VTK 9**. It makes common
tasks in 3D medical image analysis shorter and easier:

- reading, writing and processing 3D images (NIfTI, VTK, DICOM, RAW);
- working with surfaces and meshes (STL, VTK polydata);
- analysing and visualising vessel skeletons (centrelines, branches);
- quick, interactive 3D visualization of images, surfaces and skeletons.

## 2. Audience

Researchers and students who work with 3D medical images and want to load, process
and look at their data in VTK without writing a lot of boilerplate code.
The repository also serves as a portfolio of the author's work.

## 3. Scope

- Image I/O and processing helpers (thresholding, VOI extraction, resampling, edges, iso-surfaces).
- Polydata utilities and simple geometric sources (spheres, tubes, cubes, polylines, voxel surfaces).
- Rendering helpers (renderer, camera, actors, arrows, axes, labels, plane widgets).
- Skeleton analysis of vessel trees.
- Simple interactive viewers (e.g. maximum intensity projections, slice viewers).
- Export to formats readable by browser viewers: `.vtp` (polydata) and `.vti` (images).

## 4. Non-goals

- A full JavaScript / browser port of the library.
- A GUI desktop application or a web application.
- A segmentation or machine-learning framework.
- Bundling any patient data.

## 5. Principles

- **Simple, readable code** over clever abstractions.
- **Minimal dependencies**: `vtk` and `numpy` at the core; anything else is optional.
- **One importable package**: `mk_vtk/` (no `sys.path` tricks, no path helper scripts).
- **Every example runs out of the box** after setting up the environment.
- **Data**: only small synthetic data in the repository; larger public datasets are
  downloaded by a script. **Never patient data.**
- **English** for code, comments and documentation.

## 6. Repository layout

```
mk_vtk/            library package
examples/          runnable scripts: 01_*.py, 02_*.py, ...
tests/             automated tests
docs/              tutorial, API reference (api.md), screenshots
scripts/           helper scripts (API reference generator; public data download, planned)
legacy/            the original library code (2018-2019), kept for reference
pyproject.toml     project metadata and dependencies
```

## 7. Environment

- **Python ≥ 3.10** (developed on 3.12).
- **VTK 9.x** (modern `vtkmodules` imports); VTK 8 is not supported.
- **Primary setup: [uv](https://docs.astral.sh/uv/)** — `uv sync --extra full` creates a local `.venv`
  from `pyproject.toml` and `uv.lock`; `uv run python examples/01_*.py` runs an example.
- **Alternative:** standard `python3 -m venv .venv` + `pip install -e ".[full]"`.
- **Docker** is not part of the first version. A container may be added later for CI and
  headless (off-screen) rendering, e.g. tests and screenshots — not for interactive work.

## 8. Documentation

- `README.md`: installation, quick start, screenshots, related publications (list planned).
- `docs/api.md`: API reference generated from the docstrings.
- `docs/tutorial.md`: a short step-by-step tutorial, including environment setup,
  that walks through the scripts in `examples/`.
- Each example script is commented and self-contained.

## 9. Data sources

- Synthetic data generated in code (`mk_vtk.synthetic`): a ball with tubes, a skeleton tree, a helix.
- Larger data (e.g. the `normal01` vessel model) is not in the repository; examples look for it
  in `--data-dir`, `MK_VTK_DATA` or `data_local/`.
- Public datasets (with licences), downloaded by a script: **TBD**.

## 10. Browser outlook

The library stays Python + VTK. Results can be exported to `.vtp` / `.vti` files,
which browser libraries such as [vtk.js](https://kitware.github.io/vtk-js/) can display.
A browser viewer, if built, will be a **separate project**.

## 11. Relation to other projects

`mk_vtk` is one of three separate projects:

| Project | Role |
|---|---|
| `mk_vtk` | General-purpose Python + VTK helper library (this repository). |
| `vessel-analysis` (working name) | Algorithms for segmentation and visualization of 3D medical images, especially vessel networks; uses `mk_vtk` as a dependency. |
| Browser viewer (TBD) | Web/JavaScript viewer (e.g. vtk.js), visualization only; displays files exported by the Python projects. |

## 12. Status, roadmap and licence

- **Status:** first version (0.1.0), public on GitHub.
- **Roadmap:**
  - [x] Set up the environment (`pyproject.toml`, uv).
  - [x] Restructure into the `mk_vtk/` package; merge duplicated modules.
  - [x] Synthetic sample data (`mk_vtk.synthetic`).
  - [ ] Public data download script.
  - [x] Fix and run the examples one by one; add tests.
  - [x] Write the README, the tutorial and the API reference.
  - [x] Publish the repository on GitHub.
  - [ ] `CITATION.cff` and the list of related publications.
- **Licence:** BSD 3-Clause (`LICENSE`), as VTK; a `CITATION.cff` (planned) will ask to cite the related publications.
