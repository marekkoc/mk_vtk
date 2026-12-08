"""
Rendering helpers: a small ``Renderer`` class (window, camera, screenshots,
image plane widgets) and functions that build actors.

Typical use::

    r = Renderer()
    r.add(actor(poly, color=(1, 0, 0)), axes(scale=10))
    r.show()

(C) MK

Created: 2018.03.24
Updated: 2026.12.08
"""

from pathlib import Path

import numpy as np
from vtkmodules.util.numpy_support import numpy_to_vtk

# Rendering backend, interactor styles and fonts: these imports register VTK factories.
import vtkmodules.vtkInteractionStyle  # noqa: F401
import vtkmodules.vtkRenderingFreeType  # noqa: F401
import vtkmodules.vtkRenderingOpenGL2  # noqa: F401
from vtkmodules.vtkCommonCore import vtkStringArray
from vtkmodules.vtkCommonDataModel import vtkPolyData
from vtkmodules.vtkCommonTransforms import vtkTransform
from vtkmodules.vtkFiltersCore import vtkGlyph3D
from vtkmodules.vtkFiltersSources import vtkArrowSource
from vtkmodules.vtkImagingCore import vtkImageChangeInformation
from vtkmodules.vtkInteractionWidgets import vtkImagePlaneWidget
from vtkmodules.vtkIOImage import vtkPNGWriter
from vtkmodules.vtkRenderingAnnotation import vtkAxesActor
from vtkmodules.vtkRenderingCore import (
    vtkActor,
    vtkActor2D,
    vtkPolyDataMapper,
    vtkRenderer,
    vtkRenderWindow,
    vtkRenderWindowInteractor,
    vtkWindowToImageFilter,
)
from vtkmodules.vtkRenderingLabel import vtkLabeledDataMapper

from . import sources

__all__ = [
    "PARAVIEW_BLUE",
    "Renderer",
    "actor",
    "spheres",
    "arrows",
    "axes",
    "labels",
]

PARAVIEW_BLUE = (0.329412, 0.34902, 0.427451)

_AXIS_COLORS = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}
_INTERPOLATION = {"nearest": "SetResliceInterpolateToNearestNeighbour",
                  "linear": "SetResliceInterpolateToLinear",
                  "cubic": "SetResliceInterpolateToCubic"}


class Renderer:
    """
    A render window with one renderer and (for interactive use) an interactor.

    With ``offscreen=True`` nothing is shown on screen; use ``screenshot``
    (e.g. in tests or on a machine without a display).
    """

    def __init__(self, size=(800, 600), background=PARAVIEW_BLUE, offscreen=False,
                 title="mk_vtk"):
        self.renderer = vtkRenderer()
        self.renderer.SetBackground(*background)
        self.window = vtkRenderWindow()
        self.window.AddRenderer(self.renderer)
        self.window.SetSize(*size)
        self.window.SetWindowName(title)
        self.window.SetOffScreenRendering(bool(offscreen))
        self.offscreen = bool(offscreen)
        self._interactor = None
        self._widgets = []  # keep plane widgets alive as long as the renderer

    @property
    def interactor(self):
        """The window interactor, created on first use."""
        if self._interactor is None:
            self._interactor = vtkRenderWindowInteractor()
            self._interactor.SetRenderWindow(self.window)
        return self._interactor

    def add(self, *items):
        """Add actors (any vtkProp) or polydata (shown with default ``actor`` settings)."""
        for item in items:
            if isinstance(item, vtkPolyData):
                item = actor(item)
            self.renderer.AddViewProp(item)
        return self

    @property
    def camera(self):
        """The active ``vtkCamera`` (can be read, copied or replaced)."""
        return self.renderer.GetActiveCamera()

    @camera.setter
    def camera(self, cam):
        self.renderer.SetActiveCamera(cam)

    def set_camera(self, position, focal_point=(0.0, 0.0, 0.0), view_up=None):
        """Place the camera at ``position`` looking at ``focal_point``."""
        cam = self.camera
        cam.SetPosition(*position)
        cam.SetFocalPoint(*focal_point)
        if view_up is not None:
            cam.SetViewUp(*view_up)
        self.renderer.ResetCameraClippingRange()
        return self

    def reset_camera(self):
        """Fit the camera to everything in the scene."""
        self.renderer.ResetCamera()
        return self

    def add_plane_widget(self, image, axis="x", interpolation="nearest"):
        """
        Interactive slice through a ``vtkImageData`` along ``axis`` ('x', 'y' or 'z'),
        starting in the middle of the volume. Drag the plane with the mouse; press
        the axis key to toggle it. ``interpolation`` is 'nearest', 'linear' or 'cubic'.
        Returns the ``vtkImagePlaneWidget``.
        """
        axis = axis.lower()
        if axis not in _AXIS_COLORS:
            raise ValueError(f"axis must be 'x', 'y' or 'z', got {axis!r}")
        if interpolation not in _INTERPOLATION:
            raise ValueError(f"interpolation must be 'nearest', 'linear' or 'cubic', got {interpolation!r}")
        image = _extent_from_zero(image)
        w = vtkImagePlaneWidget()
        w.SetInteractor(self.interactor)
        w.SetInputData(image)
        getattr(w, f"SetPlaneOrientationTo{axis.upper()}Axes")()
        w.SetSliceIndex((image.GetDimensions()["xyz".index(axis)] - 1) // 2)
        w.RestrictPlaneToVolumeOn()
        w.DisplayTextOn()
        w.SetKeyPressActivationValue(axis)
        w.GetPlaneProperty().SetColor(*_AXIS_COLORS[axis])
        getattr(w, _INTERPOLATION[interpolation])()
        w.On()
        self._widgets.append(w)
        return w

    def render(self):
        """Redraw the window (e.g. after changing actors or the camera)."""
        self.window.Render()
        return self

    def screenshot(self, filename, scale=1):
        """
        Render and save the window as PNG; ``scale`` multiplies the resolution.
        ``.png`` is added to ``filename`` unless it already ends with it
        (``case_1.5mm`` -> ``case_1.5mm.png``). Returns the path of the saved file.
        """
        self.render()
        grab = vtkWindowToImageFilter()
        grab.SetInput(self.window)
        grab.SetScale(scale)
        grab.SetInputBufferTypeToRGB()
        grab.ReadFrontBufferOff()
        grab.Update()
        filename = Path(filename)
        if filename.suffix.lower() != ".png":
            filename = filename.with_name(filename.name + ".png")
        writer = vtkPNGWriter()
        writer.SetFileName(str(filename))
        writer.SetInputData(grab.GetOutput())
        writer.Write()
        return filename

    def show(self):
        """Open the window and start interaction (blocks until the window is closed)."""
        if self.offscreen:
            raise RuntimeError("an offscreen Renderer cannot be shown; use screenshot()")
        self.render()
        self.interactor.Initialize()
        self.interactor.Start()
        self.close()

    def close(self):
        """Release the window and stop the interactor."""
        for w in self._widgets:
            w.Off()
        self._widgets.clear()
        self.window.Finalize()
        if self._interactor is not None:
            self._interactor.TerminateApp()


def _extent_from_zero(image):
    """
    The same image with its extent starting at 0 (origin moved to keep world positions).
    vtkImagePlaneWidget places its planes as if the extent started at 0, which is not
    the case e.g. for ``image.extract_voi`` output.
    """
    x0, _, y0, _, z0, _ = image.GetExtent()
    if (x0, y0, z0) == (0, 0, 0):
        return image
    origin = [o + e * s for o, e, s in zip(image.GetOrigin(), (x0, y0, z0), image.GetSpacing())]
    change = vtkImageChangeInformation()
    change.SetInputData(image)
    change.SetOutputExtentStart(0, 0, 0)
    change.SetOutputOrigin(*origin)
    change.Update()
    return change.GetOutput()


# --- Actors ------------------------------------------------------------------

def actor(poly, color=(0.9, 0.1, 0.1), opacity=1.0, edges=False, edge_color=(1, 1, 1),
          line_width=None, point_size=None, scalars=False, backface_culling=False):
    """
    Actor for polydata.

    ``scalars=True`` colours by the active point/cell scalars (e.g. from
    ``polydata.set_colors``) instead of the single ``color``.
    """
    mapper = vtkPolyDataMapper()
    mapper.SetInputData(poly)
    mapper.SetScalarVisibility(bool(scalars))
    if scalars:
        mapper.SetScalarRange(poly.GetScalarRange())
    a = vtkActor()
    a.SetMapper(mapper)
    prop = a.GetProperty()
    prop.SetColor(*color)
    prop.SetOpacity(opacity)
    if edges:
        prop.EdgeVisibilityOn()
        prop.SetEdgeColor(*edge_color)
    if line_width:
        prop.SetLineWidth(line_width)
    if point_size:
        prop.SetPointSize(point_size)
    if backface_culling:
        prop.BackfaceCullingOn()
    return a


def spheres(points, radius=1.0, color=(0.1, 0.1, 0.9), opacity=1.0, resolution=12):
    """
    Actor with a sphere at every point; ``points`` is an (N, 3) array or polydata
    (e.g. skeleton voxels or bifurcation points).
    """
    if not isinstance(points, vtkPolyData):
        points = sources.points(np.asarray(points, dtype=float))
    glyph = vtkGlyph3D()
    glyph.SetInputData(points)
    glyph.SetSourceData(sources.sphere(radius=radius, resolution=resolution))
    glyph.ScalingOff()
    glyph.Update()
    return actor(glyph.GetOutput(), color=color, opacity=opacity)


def arrows(points, vectors, scale=1.0, color=(1.0, 1.0, 0.1), opacity=1.0, resolution=12):
    """
    Actor with an arrow from every point of ``points`` (N, 3) along the matching
    vector of ``vectors`` (N, 3); the arrow length is ``scale`` times the vector length.
    """
    pts = np.asarray(points, dtype=float).reshape(-1, 3)
    vec = np.asarray(vectors, dtype=float).reshape(-1, 3)
    if len(pts) != len(vec):
        raise ValueError(f"got {len(pts)} points but {len(vec)} vectors")
    centres = sources.points(pts)
    v = numpy_to_vtk(vec, deep=True)
    v.SetName("vectors")
    centres.GetPointData().SetVectors(v)
    arrow = vtkArrowSource()
    arrow.SetTipResolution(resolution)
    arrow.SetShaftResolution(resolution)
    glyph = vtkGlyph3D()
    glyph.SetInputData(centres)
    glyph.SetSourceConnection(arrow.GetOutputPort())
    glyph.SetVectorModeToUseVector()
    glyph.SetScaleModeToScaleByVector()
    glyph.SetScaleFactor(scale)
    glyph.Update()
    return actor(glyph.GetOutput(), color=color, opacity=opacity)


def axes(position=(0.0, 0.0, 0.0), scale=(1.0, 1.0, 1.0), label_size=14):
    """
    X (red), Y (green), Z (blue) axes at ``position``; ``scale`` is a number or 3 values.
    ``label_size`` is the font size of the X, Y, Z labels in pixels (VTK would scale
    them with the window, which makes them large and overlapping).
    """
    t = vtkTransform()
    t.Translate(*position)
    t.Scale(*np.broadcast_to(np.asarray(scale, dtype=float), (3,)))
    a = vtkAxesActor()
    a.SetUserTransform(t)
    for caption in (a.GetXAxisCaptionActor2D(), a.GetYAxisCaptionActor2D(), a.GetZAxisCaptionActor2D()):
        caption.GetTextActor().SetTextScaleModeToNone()
        caption.GetCaptionTextProperty().SetFontSize(label_size)
    return a


def labels(poly, values=None):
    """
    2D actor showing a label at every point of ``poly``: the point id, or with
    ``values`` (N,) the point's value (whole numbers without decimals), e.g.
    branch numbers at the middle points of the branches.
    """
    mapper = vtkLabeledDataMapper()
    if values is None:
        mapper.SetInputData(poly)
        mapper.SetLabelModeToLabelIds()
    else:
        values = np.asarray(values).reshape(-1)
        if len(values) != poly.GetNumberOfPoints():
            raise ValueError(f"expected {poly.GetNumberOfPoints()} values, got {len(values)}")
        if not np.issubdtype(values.dtype, np.number):
            strings = [str(v) for v in values]
        elif np.all(np.mod(values, 1) == 0):
            strings = [str(int(v)) for v in values]
        else:
            strings = [f"{v:g}" for v in values]
        texts = vtkStringArray()
        texts.SetName("labels")
        for text in strings:
            texts.InsertNextValue(text)
        labelled = vtkPolyData()
        labelled.SetPoints(poly.GetPoints())  # the input poly is not changed
        labelled.GetPointData().AddArray(texts)
        mapper.SetInputData(labelled)
        mapper.SetLabelModeToLabelFieldData()
        mapper.SetFieldDataName("labels")
    a = vtkActor2D()
    a.SetMapper(mapper)
    return a
