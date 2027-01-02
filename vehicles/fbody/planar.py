"""Rectify a small planar feature using four matched corners. No depth recovery."""

import numpy as np


def homography(corners, frame):
    """Solve the projective correspondence, with the origin at finite distance."""
    src, dst = np.asarray(corners, float), np.asarray(frame, float)
    if src.shape != (4, 2) or dst.shape != src.shape or not np.isfinite([src, dst]).all():
        raise ValueError("Expected four finite point pairs in plane coordinates")
    matrix, rhs = [], []
    for (x, y), (u, v) in zip(src, dst, strict=True):
        matrix.extend([[x, y, 1, 0, 0, 0, -x * u, -y * u], [0, 0, 0, x, y, 1, -x * v, -y * v]])
        rhs.extend([u, v])
    transform = np.r_[np.linalg.solve(matrix, rhs), 1].reshape(3, 3)
    if np.linalg.matrix_rank(transform) != 3:
        raise ValueError("Singular target frame")
    return transform


def mapped(transform, points):
    xy = np.asarray(points, float)
    q = xy @ transform[:, :2].T + transform[:, 2]
    if np.any(q[..., 2] <= 1e-10):
        raise ValueError("The plane crosses its projection horizon")
    return q[..., :2] / q[..., 2:]
