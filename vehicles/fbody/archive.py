"""Identify immutable saved pairs for reviews and photo checks."""

from hashlib import sha256


def digest_file(path):
    digest = sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def pair(folder):
    return {"nativeSha256": digest_file(folder / "study.npz"), "glbSha256": digest_file(folder / "study.glb")}
