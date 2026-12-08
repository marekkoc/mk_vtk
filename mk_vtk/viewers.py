"""
Quick 2D looks at 3D numpy volumes with matplotlib (needs ``mk_vtk[full]``).

- ``mip``: maximum intensity projections along x, y and z, side by side.
- ``SliceViewer``: scroll through slices with the mouse wheel or a slider.

Volumes use (x, y, z) axis order, as in ``image.to_numpy`` and ``io_numpy.load``.
Images are drawn with the first remaining axis horizontal and the origin at the
bottom left.

(C) MK

Created: 2018.12.01
Updated: 2026.12.08
"""

import numpy as np

__all__ = ["mip", "SliceViewer"]

_AXES = "xyz"


def _pyplot():
    try:
        import matplotlib.pyplot as plt
    except ImportError as e:
        raise ImportError("viewers need matplotlib: pip install 'mk_vtk[full]'") from e
    return plt


def _check(volume):
    volume = np.asarray(volume)
    if volume.ndim != 3:
        raise ValueError(f"expected a 3D array, got shape {volume.shape}")
    return volume


def _aspect(spacing, axis):
    i, j = (a for a in range(3) if a != axis)
    return spacing[j] / spacing[i]


def mip(volume, title=None, cmap="gray", spacing=(1.0, 1.0, 1.0)):
    """
    Show maximum intensity projections along x, y and z in one figure.
    Returns the matplotlib ``Figure``; call ``plt.show()`` to display it.
    """
    plt = _pyplot()
    volume = _check(volume)
    fig, axs = plt.subplots(1, 3, figsize=(12, 4.5))
    for axis, ax in enumerate(axs):
        i, j = (a for a in range(3) if a != axis)
        ax.imshow(volume.max(axis=axis).T, origin="lower", cmap=cmap,
                  aspect=_aspect(spacing, axis))
        ax.set_title(f"MIP along {_AXES[axis]}")
        ax.set_xlabel(_AXES[i])
        ax.set_ylabel(_AXES[j])
    if title:
        fig.suptitle(title)
    fig.tight_layout()
    return fig


def _axis_index(axis):
    """0, 1 or 2 from 0/1/2 or 'x'/'y'/'z' (any case); ValueError otherwise."""
    if isinstance(axis, str):
        if axis.lower() in ("x", "y", "z"):
            return _AXES.index(axis.lower())
    elif int(axis) in (0, 1, 2):
        return int(axis)
    raise ValueError(f"axis must be 0, 1, 2 or 'x', 'y', 'z', got {axis!r}")


class SliceViewer:
    """
    Browse slices of a volume perpendicular to ``axis`` (0/'x', 1/'y', 2/'z';
    upper case is fine) with the mouse wheel or the slider. Create it, then call ``show()``.
    """

    def __init__(self, volume, axis=2, cmap="gray", title="Volume", spacing=(1.0, 1.0, 1.0)):
        plt = _pyplot()
        from matplotlib.widgets import Slider

        self.volume = _check(volume)
        self.axis = _axis_index(axis)
        self.title = title
        self.count = self.volume.shape[self.axis]
        self.index = self.count // 2
        i, j = (a for a in range(3) if a != self.axis)

        self.fig, self.ax = plt.subplots()
        self.fig.subplots_adjust(bottom=0.2)
        vmin, vmax = self.volume.min(), self.volume.max()
        self.image = self.ax.imshow(self._slice(), origin="lower", cmap=cmap,
                                    vmin=vmin, vmax=vmax, aspect=_aspect(spacing, self.axis))
        self.ax.set_xlabel(_AXES[i])
        self.ax.set_ylabel(_AXES[j])
        self.fig.text(0.02, 0.02, f"min={vmin}, max={vmax}, dtype={self.volume.dtype}, "
                                  f"shape={self.volume.shape}", fontsize=8)
        slider_ax = self.fig.add_axes([0.2, 0.08, 0.6, 0.04])
        self.slider = Slider(slider_ax, _AXES[self.axis], 0, self.count - 1,
                             valinit=self.index, valstep=1)
        self.slider.on_changed(self.set_index)
        self.fig.canvas.mpl_connect("scroll_event", self.on_scroll)
        self._update()

    def _slice(self):
        return np.take(self.volume, self.index, axis=self.axis).T

    def _update(self):
        self.image.set_data(self._slice())
        self.ax.set_title(f"{self.title}: {_AXES[self.axis]} = {self.index}")
        self.fig.canvas.draw_idle()

    def set_index(self, index):
        """Show slice ``index`` (clipped to the valid range)."""
        self.index = int(np.clip(index, 0, self.count - 1))
        if self.slider.val != self.index:
            self.slider.set_val(self.index)  # calls set_index again, then returns above
        self._update()

    def on_scroll(self, event):
        """Mouse wheel handler: one slice up or down."""
        self.set_index(self.index + (1 if event.button == "up" else -1))

    def show(self):
        """Open the matplotlib window (blocks until it is closed)."""
        _pyplot().show()
