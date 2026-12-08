# mk_vtk API reference

Generated from the docstrings by `scripts/make_api_docs.py`; do not edit by hand.
The same text is available in a terminal: `uv run python -m pydoc mk_vtk.image`.

Arrays use (x, y, z) axis order. Modules:

- [`mk_vtk.image`](#mk_vtkimage)
- [`mk_vtk.io_numpy`](#mk_vtkio_numpy)
- [`mk_vtk.mesh_io`](#mk_vtkmesh_io)
- [`mk_vtk.polydata`](#mk_vtkpolydata)
- [`mk_vtk.sources`](#mk_vtksources)
- [`mk_vtk.synthetic`](#mk_vtksynthetic)
- [`mk_vtk.render`](#mk_vtkrender)
- [`mk_vtk.viewers`](#mk_vtkviewers)
- [`mk_vtk.skeleton`](#mk_vtkskeleton)
- [`mk_vtk.labeling`](#mk_vtklabeling)
- [`mk_vtk.curves`](#mk_vtkcurves)

## `mk_vtk.image`

3D image helpers: reading and writing (NIfTI, DICOM, RAW, .vtk, .vti), numpy
conversion, info, VOI extraction, resampling, thresholding, edges (gradient
magnitude) and iso-surfaces.

All functions take and return `vtkImageData` (except the numpy converters).
numpy arrays use (x, y, z) axis order, matching `vtkImageData.GetDimensions()`.

### `image.read_dicom(folder)`

Read a DICOM series from a folder.

### `image.read_raw(filename, extent=(0, 255, 0, 255, 0, 255), spacing=(1.0, 1.0, 1.0), origin=(0.0, 0.0, 0.0), scalar_type=3, big_endian=False)`

Read a headerless RAW volume (one scalar component).

Voxels are read in file order, x fastest (no y flip), so the result matches
`np.fromfile(...).reshape(shape, order="F")`.

### `image.read_vtk(filename)`

Read a legacy VTK structured points file (.vtk).

### `image.read_nifti(filename, with_reader=False)`

Read a NIfTI file (.nii, .nii.gz).

With `with_reader=True` returns `(image, reader)`; pass the reader to
`write_nifti(..., header_from=reader)` to keep the original header.

### `image.read_vti(filename)`

Read an XML VTK image file (.vti).

### `image.write_vtk(image, filename)`

Write an image as a legacy VTK structured points file (.vtk).

### `image.write_nifti(image, filename, header_from=None)`

Write an image as NIfTI (.nii, .nii.gz).

`header_from`: a `vtkNIFTIImageReader` whose header, qfac and
q/s-form matrices are copied to the output file.

### `image.write_vti(image, filename, compress=True)`

Write an image as an XML VTK file (.vti), e.g. for ParaView or vtk.js.

### `image.to_numpy(image)`

Return the scalars of a 3D `vtkImageData` as a numpy array of shape (x, y, z),
or (x, y, z, C) for C > 1 components per voxel (e.g. RGB, vectors).

### `image.from_numpy(array, spacing=(1.0, 1.0, 1.0), origin=(0.0, 0.0, 0.0))`

Create a `vtkImageData` from a 3D numpy array of shape (x, y, z).

The VTK scalar type follows the numpy dtype (a bool mask becomes uint8 0/1);
the data is copied.

### `image.print_info(image, name='VTK image')`

Print basic geometry and type information about a `vtkImageData`.

### `image.print_numpy_info(array, name='numpy array')`

Print min, max, mean, dtype and shape of a numpy array.

### `image.extract_voi(image, region, sample_rate=(1, 1, 1))`

Extract a volume of interest; `region = (x0, x1, y0, y1, z0, z1)` in voxel indices.

### `image.resample(image, spacing=(1.0, 1.0, 1.0), method='cubic')`

Resample an image to a new voxel spacing; `method`: 'nearest', 'linear' or 'cubic'.

### `image.threshold_upper(image, lower, in_value=255, out_value=0)`

Set voxels >= `lower` to `in_value` and the rest to `out_value`.

### `image.gradient_magnitude(image, sigma=1.0)`

Edge map: magnitude of the 3D intensity gradient, as float32.

The image is first smoothed with a Gaussian of standard deviation `sigma`
in voxels (`sigma=0` skips smoothing). Derivatives use the voxel spacing,
so the result is in intensity units per mm (or per spacing unit).

### `image.iso_surface(image, value, normals=True)`

Iso-surface (marching cubes / flying edges) at `value` as triangle polydata.

## `mk_vtk.io_numpy`

Loading and saving 3D images as numpy arrays (without VTK).

`load` chooses the reader by file extension: NIfTI (.nii, .nii.gz; needs
nibabel), NumPy (.npy), headerless RAW (.raw), MATLAB (.mat; needs scipy) and
VES vessel-tree text files (.ves). `save_nifti` writes NIfTI with nibabel.
Optional dependencies are installed with `mk_vtk[full]`.

### `io_numpy.load(filename, *, with_affine=False, dtype=None, shape=None, order='F', key=None)`

Load an image or array file into a numpy array.

- `.nii` / `.nii.gz`: data in the stored type; with `with_affine=True`
  returns `(data, affine)` (4x4 voxel-to-world matrix).
- `.npy`: the saved array.
- `.raw`: needs `dtype` and `shape`; `order="F"` means x changes
  fastest in the file (as in `image.read_raw`), `"C"` means z fastest.
- `.mat`: the variable `key`; may be omitted if the file holds one variable.
- `.ves`: whitespace-separated numbers after one header line, as float.

### `io_numpy.save_nifti(array, filename, affine=None, spacing=None, header_from=None)`

Save a numpy array as NIfTI, keeping its data type (bool is saved as uint8).

The voxel-to-world matrix is taken from, in this order: `affine`,
`header_from` (a NIfTI file name or nibabel image, whose header is also
copied), `spacing` (diagonal matrix), or the identity.

## `mk_vtk.mesh_io`

Reading and writing surfaces (vtkPolyData): STL, legacy VTK (.vtk) and XML VTK (.vtp).

`.vtp` files can be opened in ParaView and in browser viewers such as vtk.js.

### `mesh_io.read_stl(filename)`

Read an STL file (ASCII or binary).

### `mesh_io.write_stl(poly, filename, binary=True)`

Write polydata as STL; polygons should be triangles (see `polydata.triangulate`).

### `mesh_io.read_vtk(filename)`

Read a legacy VTK file (.vtk) as polydata.

Polydata files are returned as they are; other datasets (e.g. unstructured
grids) are converted to their outer surface.

### `mesh_io.write_vtk(poly, filename, binary=False)`

Write polydata as a legacy VTK file (.vtk).

### `mesh_io.read_vtp(filename)`

Read an XML VTK polydata file (.vtp).

### `mesh_io.write_vtp(poly, filename)`

Write polydata as an XML VTK file (.vtp), e.g. for ParaView or vtk.js.

## `mk_vtk.polydata`

vtkPolyData helpers: info, colors, cleaning, triangulation, appending, outline, edges.

Functions return new `vtkPolyData` objects; only `set_colors` and
`delete_cell` modify their input in place (and return it for convenience).

### `polydata.print_info(poly, name='PolyData', points=False, cells=False)`

Print the number of points and cells; optionally list points and cells.

### `polydata.set_colors(poly, colors, on='points', name='Colors')`

Set RGB colors (0-255) as the active scalars of points or cells.

`colors` is one (r, g, b) triple for all elements, or an (N, 3) array
with one row per point (`on="points"`) or cell (`on="cells"`).

### `polydata.clean(poly, tolerance=0.0)`

Merge duplicate points and remove degenerate cells.

`tolerance` is a fraction of the bounding box diagonal (0 = exact duplicates only).

### `polydata.triangulate(poly)`

Convert polygons and strips to triangles.

### `polydata.append(polys)`

Append a list of polydata into one polydata (points are not merged; see `clean`).

### `polydata.outline(dataset)`

Return the bounding box of any VTK dataset as 12 lines.

### `polydata.edges(poly)`

Return the edges of all cells as lines (a wireframe of the object).

### `polydata.delete_cell(poly, cell_id)`

Remove one cell from `poly` in place and return it.

## `mk_vtk.sources`

Simple geometry sources returning vtkPolyData: points, lines, triangles, meshes,
cubes, spheres, tubes, triangle strips and the blocky surface of a voxel mask.

### `sources.points(coords)`

Point cloud: one vertex cell per point; `coords` is (N, 3).

### `sources.polyline(coords)`

Line segments joining consecutive points of `coords` (N, 3).

### `sources.triangle(p1, p2, p3)`

A single triangle from three (x, y, z) points.

### `sources.mesh(vertices, faces)`

Polygonal mesh from vertices (N, 3) and faces (lists of vertex indices).

### `sources.cube(center=(0.0, 0.0, 0.0), size=(1.0, 1.0, 1.0))`

Axis-aligned box with the given center and side lengths.

### `sources.sphere(center=(0.0, 0.0, 0.0), radius=1.0, resolution=16)`

Sphere with the given center, radius and theta/phi resolution.

### `sources.cubes_at_points(coords, size=1.0, values=None)`

One cube of side `size` (a number or (sx, sy, sz)) centred at each point
of `coords` (N, 3). With `values` (N,) every cube gets its value as point
scalars named "values" (e.g. voxel intensities, for colouring).

### `sources.tubes(starts, ends, radii, sides=12, joints=True, values=None)`

Tubes (cylinders) from `starts` (N, 3) to `ends` (N, 3) with `radii` (N,),
e.g. the segments of a vessel tree model. With `joints=True` a sphere of the
segment's radius is added at both ends of every segment, so that joined tubes
have no gaps. All points carry their segment's radius as point scalars named
"radius" (for colouring, e.g. `render.actor(poly, scalars=True)`). With
`values` (N,) every segment also gets its value in the point array "values",
which then becomes the active scalars (e.g. a label or a random number per segment).

### `sources.triangle_strip_vertices(p0, p1, height, k=4)`

Vertices of a strip of 2*k triangles between segment p0-p1 and the same
segment shifted by vector `height`. Returns a (2*(k+1), 3) array in
triangle-strip order (bottom, top, bottom, top, ...).

### `sources.triangle_strip(vertices)`

Triangle strip through `vertices` (N, 3), e.g. from `triangle_strip_vertices`.

### `sources.voxel_surface(mask, spacing=(1.0, 1.0, 1.0), origin=(0.0, 0.0, 0.0))`

Blocky surface of a 3D binary mask (x, y, z): two triangles for every voxel
face that touches the background. Shared corners are merged, so the result
is a closed, consistently oriented triangle mesh (ready for `write_stl`).

Voxel (i, j, k) is centred at `origin + (i, j, k) * spacing`, as in `image.from_numpy`.

## `mk_vtk.synthetic`

Small synthetic 3D data for examples and tests (numpy arrays, (x, y, z) axis order).

- `ball_and_tubes`: a grey-level volume with a ball and two straight "vessels"
  on a noisy background.
- `draw_line`: a one-voxel-thick, 26-connected line in a volume.
- `tree_skeleton`: a one-voxel-thick vessel tree (trunk and branches).
- `helix`: points of a helix, a smooth 3D curve like a vessel centreline.

### `synthetic.ball_and_tubes(shape=(80, 80, 40), spacing=(0.5, 0.5, 1.0), value=200, background=30, noise=10, seed=0)`

uint8 volume: a ball (radius 7.5 mm) in the middle, a tube along x
(radius 2 mm) through it and a diagonal tube (radius 1.5 mm) above it, all
set to `value`, on a Gaussian-noise background. Sizes are in millimetres,
so the shapes stay round for any `spacing`; the defaults fit `shape`.

### `synthetic.draw_line(volume, start, end, value=1)`

Set a 26-connected, one-voxel-thick line from `start` to `end` (inclusive).

### `synthetic.tree_skeleton(shape=(60, 60, 35), segments=[((5, 30, 15), (25, 30, 15)), ((25, 30, 15), (40, 18, 15)), ((40, 18, 15), (55, 10, 12)), ((40, 18, 15), (50, 22, 30)), ((25, 30, 15), (45, 45, 22))])`

uint8 volume with a one-voxel-thick tree: 4 end points and 2 bifurcations.

### `synthetic.helix(n=40, radius=10.0, pitch=8.0, turns=2.0)`

(n, 3) points of a helix around the z axis, starting at (radius, 0, 0);
`pitch` is the rise per turn (same units as `radius`).

### `synthetic.TREE_SEGMENTS(...)`

Built-in mutable sequence.

If no argument is given, the constructor creates a new empty list.
The argument must be an iterable if specified.

## `mk_vtk.render`

Rendering helpers: a small `Renderer` class (window, camera, screenshots,
image plane widgets) and functions that build actors.

Typical use::

    r = Renderer()
    r.add(actor(poly, color=(1, 0, 0)), axes(scale=10))
    r.show()

### `render.PARAVIEW_BLUE(...)`

Built-in immutable sequence.

If no argument is given, the constructor returns an empty tuple.
If iterable is specified the tuple is initialized from iterable's items.

If the argument is a tuple, the return value is the same object.

### class `render.Renderer(size=(800, 600), background=(0.329412, 0.34902, 0.427451), offscreen=False, title='mk_vtk')`

A render window with one renderer and (for interactive use) an interactor.

With `offscreen=True` nothing is shown on screen; use `screenshot`
(e.g. in tests or on a machine without a display).

- `interactor` *(property)*: The window interactor, created on first use.

- `add(*items)`: Add actors (any vtkProp) or polydata (shown with default `actor` settings).

- `camera` *(property)*: The active `vtkCamera` (can be read, copied or replaced).

- `set_camera(position, focal_point=(0.0, 0.0, 0.0), view_up=None)`: Place the camera at `position` looking at `focal_point`.

- `reset_camera()`: Fit the camera to everything in the scene.

- `add_plane_widget(image, axis='x', interpolation='nearest')`: Interactive slice through a `vtkImageData` along `axis` ('x', 'y' or 'z'),
  starting in the middle of the volume. Drag the plane with the mouse; press
  the axis key to toggle it. `interpolation` is 'nearest', 'linear' or 'cubic'.
  Returns the `vtkImagePlaneWidget`.

- `render()`: Redraw the window (e.g. after changing actors or the camera).

- `screenshot(filename, scale=1)`: Render and save the window as PNG; `scale` multiplies the resolution.
  `.png` is added to `filename` unless it already ends with it
  (`case_1.5mm` -> `case_1.5mm.png`). Returns the path of the saved file.

- `show()`: Open the window and start interaction (blocks until the window is closed).

- `close()`: Release the window and stop the interactor.

### `render.actor(poly, color=(0.9, 0.1, 0.1), opacity=1.0, edges=False, edge_color=(1, 1, 1), line_width=None, point_size=None, scalars=False, backface_culling=False)`

Actor for polydata.

`scalars=True` colours by the active point/cell scalars (e.g. from
`polydata.set_colors`) instead of the single `color`.

### `render.spheres(points, radius=1.0, color=(0.1, 0.1, 0.9), opacity=1.0, resolution=12)`

Actor with a sphere at every point; `points` is an (N, 3) array or polydata
(e.g. skeleton voxels or bifurcation points).

### `render.arrows(points, vectors, scale=1.0, color=(1.0, 1.0, 0.1), opacity=1.0, resolution=12)`

Actor with an arrow from every point of `points` (N, 3) along the matching
vector of `vectors` (N, 3); the arrow length is `scale` times the vector length.

### `render.axes(position=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), label_size=14)`

X (red), Y (green), Z (blue) axes at `position`; `scale` is a number or 3 values.
`label_size` is the font size of the X, Y, Z labels in pixels (VTK would scale
them with the window, which makes them large and overlapping).

### `render.labels(poly, values=None)`

2D actor showing a label at every point of `poly`: the point id, or with
`values` (N,) the point's value (whole numbers without decimals), e.g.
branch numbers at the middle points of the branches.

## `mk_vtk.viewers`

Quick 2D looks at 3D numpy volumes with matplotlib (needs `mk_vtk[full]`).

- `mip`: maximum intensity projections along x, y and z, side by side.
- `SliceViewer`: scroll through slices with the mouse wheel or a slider.

Volumes use (x, y, z) axis order, as in `image.to_numpy` and `io_numpy.load`.
Images are drawn with the first remaining axis horizontal and the origin at the
bottom left.

### `viewers.mip(volume, title=None, cmap='gray', spacing=(1.0, 1.0, 1.0))`

Show maximum intensity projections along x, y and z in one figure.
Returns the matplotlib `Figure`; call `plt.show()` to display it.

### class `viewers.SliceViewer(volume, axis=2, cmap='gray', title='Volume', spacing=(1.0, 1.0, 1.0))`

Browse slices of a volume perpendicular to `axis` (0/'x', 1/'y', 2/'z';
upper case is fine) with the mouse wheel or the slider. Create it, then call `show()`.

- `set_index(index)`: Show slice `index` (clipped to the valid range).

- `on_scroll(event)`: Mouse wheel handler: one slice up or down.

- `show()`: Open the matplotlib window (blocks until it is closed).

## `mk_vtk.skeleton`

Analysis of binary 3D objects and their skeletons (e.g. vessel centrelines),
using numpy only.

- `neighbour_count`: number of 26-connected neighbours of every object voxel.
- `branch_count`: number of separate branches that meet at every object voxel
  (a staircase step is not a bifurcation).
- `SkeletonAnalyzer`: classifies skeleton voxels into end points, branch
  voxels and bifurcations by their branch count.
- `split_branches`: splits a skeleton into branches (chains of voxels
  between end points and bifurcations), each ordered from one end to the other.
- `boundary_mask`: object voxels that touch the background through a face
  (the outer layer of an object), as opposed to inner voxels.

Arrays use (x, y, z) axis order, as in `image.to_numpy`.

### `skeleton.neighbour_count(data)`

For every object voxel (value > 0): how many of its 26 neighbours belong to
the object. Background voxels get 0. Returns an int array of the input shape.

### `skeleton.branch_count(data)`

For every object voxel (value > 0): how many separate branches meet at it.

The object is taken as a graph of 26-connected voxels without redundant
diagonal edges: the edge between two voxels is dropped when a third object
voxel next to both gives a path of two shorter steps (connectivity does not
change). The branch count is the number of edges left at the voxel. Unlike
`neighbour_count`, a voxel in a staircase step (a face and a diagonal
neighbour on the same side) gets 2, not 3. Isolated voxels get 0, branch
ends 1, voxels inside a branch 2, bifurcations 3 or more. Background voxels
get 0. Returns an int array of the input shape.

### `skeleton.boundary_mask(data)`

Object voxels with at least one of their 6 face neighbours in the background.
`data & ~boundary_mask(data)` gives the inner voxels.

### `skeleton.split_branches(skeleton)`

Split a one-voxel-thick skeleton (26-connectivity) into branches.

The skeleton is taken as the graph described in `branch_count`.
Bifurcation voxels (3 or more branches) are removed; every connected chain of
the remaining voxels is one branch, so branches meeting at a bifurcation stay
separate even when their voxels touch diagonally. Returns a list of (N, 3) int
arrays of voxel indices, each ordered along the branch (from an end, or from
any voxel of a closed loop), longest first. Voxels of staircase steps are not
skipped. Isolated voxels give branches of length 1. The bifurcation voxels
themselves are `SkeletonAnalyzer(skeleton).bifurcations`.

### class `skeleton.SkeletonAnalyzer(skeleton)`

Characteristic points of a one-voxel-thick 3D skeleton (26-connectivity).

Voxels are classified by the number of branches that meet at them
(`branch_count`), so staircase steps are not taken for bifurcations.
Attributes (voxel indices as (N, 3) arrays):
    `isolated`     - voxels without neighbours,
    `end_points`   - voxels with 1 branch (branch ends),
    `branch_voxels`- voxels with 2 branches (inside a branch),
    `bifurcations` - voxels with 3 or more branches.
`by_count[n]` gives the voxels with exactly `n` branches;
`neighbours` holds `neighbour_count` and `branches` `branch_count`.

- `voxel_count` *(property)*: Number of skeleton voxels.

- `isolated` *(property)*: Voxels without neighbours, (N, 3).

- `end_points` *(property)*: Voxels with 1 branch (branch ends), (N, 3).

- `branch_voxels` *(property)*: Voxels with 2 branches (inside a branch), (N, 3).

- `bifurcations` *(property)*: Voxels with 3 or more branches, (N, 3).

- `summary()`: Number of voxels for each branch count, e.g. `{1: 3, 2: 8, 3: 1}`.

## `mk_vtk.labeling`

Connected-component labelling of 3D binary images (needs scipy: `mk_vtk[full]`).

Connectivity: 1 = 6 face neighbours, 2 = 18 (faces + edges), 3 = 26 (faces + edges + corners).

### `labeling.label(data, connectivity=3)`

Label connected objects (voxels > 0). Returns `(labels, n)`: an int32 array
with 0 for background and 1..n for the objects, and the number of objects.

### `labeling.object_sizes(labels)`

Voxel count of every label; index 0 is the background.

### `labeling.relabel_by_size(labels)`

Renumber objects so that 1 is the largest, 2 the second largest, and so on.

### `labeling.keep_largest(data, n=1, connectivity=3)`

Boolean mask with only the `n` largest objects.

### `labeling.remove_small(data, min_voxels, connectivity=3)`

Boolean mask without objects smaller than `min_voxels`.

## `mk_vtk.curves`

Helpers for 3D curves given as (N, 3) point arrays (e.g. vessel centrelines).

### `curves.smooth(coords, window=5)`

Moving average of the curve `coords` (N, 3) over `window` points (odd, >= 1),
e.g. to turn a staircase of skeleton voxels into a smooth centreline.
Near the ends the window shrinks symmetrically, so the first and last points
stay where they are. Returns a float (N, 3) array.

### `curves.tangents(coords)`

Unit tangent vectors (N, 3) of the curve through `coords` (N, 3), N >= 2:
central differences inside, one-sided differences at both ends.
Raises `ValueError` if two consecutive points are equal, or if the curve
turns back on itself (`coords[i - 1] == coords[i + 1]`): the tangent is undefined there.
