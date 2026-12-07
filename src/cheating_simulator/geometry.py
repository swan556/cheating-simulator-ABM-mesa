"""Pure 2D toroidal geometry helpers."""

from __future__ import annotations

import math

import numpy as np
from numpy.typing import ArrayLike


def wrap_coord(val: float, period: float) -> float:
    """Wrap ``val`` into ``[0.0, period)``, snapping IEEE-754 boundary rounding to ``0.0``."""
    wrapped = val % period
    return 0.0 if wrapped >= period else wrapped


def _unpack_size(size: ArrayLike) -> tuple[float, float]:
    if isinstance(size, np.ndarray):
        if size.shape != (2,):
            raise ValueError("size must be a finite positive 2-element sequence (width, height)")
        w, h = float(size[0]), float(size[1])
    else:
        try:
            seq = list(size)  # type: ignore[arg-type]
        except TypeError as exc:
            raise ValueError(
                "size must be a finite positive 2-element sequence (width, height)"
            ) from exc
        if len(seq) != 2:
            raise ValueError("size must be a finite positive 2-element sequence (width, height)")
        w, h = float(seq[0]), float(seq[1])
    if not (math.isfinite(w) and math.isfinite(h) and w > 0.0 and h > 0.0):
        raise ValueError("size must be a finite positive 2-element sequence (width, height)")
    return w, h


def _unpack_point(point: ArrayLike, label: str = "point") -> tuple[float, float]:
    if isinstance(point, np.ndarray):
        if point.shape != (2,):
            raise ValueError(f"{label} must be a finite 2D coordinate")
        x, y = float(point[0]), float(point[1])
    else:
        try:
            seq = list(point)  # type: ignore[arg-type]
        except TypeError as exc:
            raise ValueError(f"{label} must be a finite 2D coordinate") from exc
        if len(seq) != 2:
            raise ValueError(f"{label} must be a finite 2D coordinate")
        x, y = float(seq[0]), float(seq[1])
    if not (math.isfinite(x) and math.isfinite(y)):
        raise ValueError(f"{label} must be a finite 2D coordinate")
    return x, y


def torus_distance_xy(
    x1: float, y1: float, x2: float, y2: float, width: float, height: float
) -> float:
    """Fast scalar Euclidean distance on a ``[0, width) x [0, height)`` torus."""
    dx = (x2 - x1) % width
    if dx > 0.5 * width:
        dx -= width
    dy = (y2 - y1) % height
    if dy > 0.5 * height:
        dy -= height
    return math.hypot(dx, dy)


def step_toward_torus_xy(
    cx: float,
    cy: float,
    tx: float,
    ty: float,
    max_step: float,
    width: float,
    height: float,
) -> tuple[float, float]:
    """Fast scalar shortest-path toroidal step returning coordinates in ``[0, width) x [0, height)``."""
    px = wrap_coord(cx, width)
    py = wrap_coord(cy, height)
    qx = wrap_coord(tx, width)
    qy = wrap_coord(ty, height)
    dx = (qx - px) % width
    if dx > 0.5 * width:
        dx -= width
    dy = (qy - py) % height
    if dy > 0.5 * height:
        dy -= height
    dist = math.hypot(dx, dy)
    if dist == 0.0 or dist <= max_step:
        return qx, qy
    scale = max_step / dist
    return wrap_coord(px + dx * scale, width), wrap_coord(py + dy * scale, height)


def wrap_point(point: ArrayLike, size: ArrayLike) -> np.ndarray:
    """Wrap a 2D coordinate into ``[0, width) x [0, height)``."""
    w, h = _unpack_size(size)
    x, y = _unpack_point(point, "point")
    return np.array((wrap_coord(x, w), wrap_coord(y, h)), dtype=float)


def torus_delta(src: ArrayLike, dst: ArrayLike, size: ArrayLike) -> np.ndarray:
    """Return the minimum-image displacement vector from ``src`` to ``dst`` on a 2D torus."""
    w, h = _unpack_size(size)
    sx, sy = _unpack_point(src, "src must be 2D coordinates")
    tx, ty = _unpack_point(dst, "dst must be 2D coordinates")
    dx = (tx - sx) % w
    if dx > 0.5 * w:
        dx -= w
    dy = (ty - sy) % h
    if dy > 0.5 * h:
        dy -= h
    return np.array((dx, dy), dtype=float)


def torus_distance(a: ArrayLike, b: ArrayLike, size: ArrayLike) -> float:
    """Return minimum-image Euclidean distance between ``a`` and ``b`` on a 2D torus."""
    w, h = _unpack_size(size)
    ax, ay = _unpack_point(a, "a")
    bx, by = _unpack_point(b, "b")
    return torus_distance_xy(ax, ay, bx, by, w, h)


def step_toward_torus(
    current: ArrayLike,
    target: ArrayLike,
    max_step: float,
    size: ArrayLike,
) -> np.ndarray:
    """Advance ``current`` toward ``target`` along the shortest toroidal path without overshoot."""
    if max_step < 0.0 or not math.isfinite(max_step):
        raise ValueError("max_step must be finite and non-negative")
    w, h = _unpack_size(size)
    cx, cy = _unpack_point(current, "current")
    tx, ty = _unpack_point(target, "target")
    nx, ny = step_toward_torus_xy(cx, cy, tx, ty, max_step, w, h)
    return np.array((nx, ny), dtype=float)
