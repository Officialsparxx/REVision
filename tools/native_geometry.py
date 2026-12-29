"""Lossless surface rows. Only authoring needs NumPy, offline builds do not."""

FLOAT_BYTES = {"native-f32-v1": 4, "native-f64-v1": 8}


def row_bytes(row):
    n, t = row["n"], row["t"]
    if type(n) is not int or type(t) is not int or min(n, t) <= 0:
        raise ValueError("Invalid geometry counts")
    visibility = 4 * ((n + 3) // 4)
    frames = row.get("positionFrames", 1)
    if type(frames) is not int or frames < 1:
        raise ValueError("Invalid surface frame count")
    if "encoding" not in row and "corners" not in row and frames == 1:
        return 12 * (n + t) + visibility
    width = FLOAT_BYTES.get(row.get("encoding"))
    corners = row.get("corners")
    if width is None or corners not in (3, 4) or row.get("shading", "face") not in ("face", "corner"):
        raise ValueError("Unsupported native surface encoding")
    if corners == 4 and t % 2:
        raise ValueError("Incomplete quad")
    return 3 * width * n * frames + (8 if corners == 4 else 12) * t + visibility


def native_summary(entries):
    native = [row for row in entries if "encoding" in row]
    if not native:
        return None
    return {
        "schema": 1,
        "rows": len(native),
        "vertices": sum(row["n"] for row in native),
        "polygons": sum(row["t"] // (row["corners"] - 2) for row in native),
    }


def encode_surface(points, polygons, visibility):
    """Accept only original float positions, local integer faces and uint8 lighting.

    Return the row fields and aligned payload. Delta coding operates on 32-bit
    words of the bit pattern, including both halves of a double independently.
    """
    import numpy as np

    if points.ndim not in (2, 3) or points.shape[-1] != 3 or points.dtype not in ("<f4", "<f8"):
        raise ValueError("Expected float32 or float64 millimetre triplets")
    n = points.shape[-2]
    frames = len(points) if points.ndim == 3 else 1
    if not n or not frames or not np.isfinite(points).all():
        raise ValueError("Missing or invalid points")
    if polygons.ndim != 2 or polygons.shape[1] not in (3, 4) or polygons.dtype.kind not in "iu":
        raise ValueError("Expected triangle or quad indices")
    if not len(polygons) or polygons.min() < 0 or polygons.max() >= n or n > 2**32:
        raise ValueError("Invalid polygon index")
    if visibility.dtype != "u1" or visibility.shape != (n,):
        raise ValueError("Expected one visibility byte per vertex")
    size = points.dtype.itemsize
    corners = polygons.shape[1]
    row = dict(n=n, t=len(polygons) * (corners - 2), corners=corners, encoding=f"native-f{8*size}-v1")
    if frames > 1:
        row["positionFrames"] = frames
    # Separate the byte lanes of the coordinate deltas so repeated high bits
    # stay together. Face deltas compress well in their original corner order.
    def deltas(words):
        return np.diff(words, axis=0, prepend=np.zeros((1, words.shape[1]), dtype="<u4"))

    words = np.ascontiguousarray(points).reshape(-1, 3).view("<u4")
    data = b"".join((
        deltas(words).view("u1").T.tobytes(),
        deltas(polygons.astype("<u4", copy=False)).tobytes(),
        visibility.tobytes(),
        bytes((-n) % 4),
    ))
    if len(data) != row_bytes(row):
        raise ValueError("Bad native geometry layout")
    return row, data
