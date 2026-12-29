# Original-resolution models

Use the best supported source for each component. Keep editable masters, part identities, datums and earlier revisions. A viewer package preserves the surface data supplied to its encoder. Parametric history, CAD constraints and evidence still belong with their sources.

## Preparing an assembly

1. Identify the exact year, market, body and powertrain. Compare the actual authoring coordinates and local faces at every part boundary. If several parts share a material, retain their order and the boundaries needed to reverse the grouping in a local proof.
2. Select one revision for each role. Retire older replacements as a set. Check the steering, suspension and cradle together. Keep vehicle placement, moving panels and option controls separate from the geometry.
3. Read positions before grid rounding or simplification. Keep triangle and quad winding. Convert only the axes to viewer order, in millimetres. Verify the inverse transform against the source. Preserve coordinate precision including signed zero.
4. Pass positions, local indices and one display visibility byte per vertex to `encode_surface` in `tools/native_geometry.py` in the source tree. This authoring step uses NumPy. Store its row fields with the matching group, material and controls. Use separate rows at changes in source precision or polygon size. Gzip the concatenated rows. Recompute table counts and the dependent assembly hashes together in a separate edition.
5. Hash positions, local faces and visibility **before** encoding. Use the viewer decoder in `app/native-geometry.mjs` for an independent readback. Require exact equality. Test every affected assembly and option and compare the assembled GLB with the displayed surfaces. Record the stored count, visible count and any cleanup or unit conversion separately.

## Binary layout

Each row begins at a four-byte boundary. Integers and floating-point words are little-endian. `n` counts vertices. `t` counts triangles after splitting quads and before display cleanup. The table's `nativeSurfaces` summary counts native rows, vertices and original polygons. Counts include mutually exclusive alternatives.

| Field | Content |
| --- | --- |
| `encoding` | `native-f32-v1` or `native-f64-v1` for 32-bit or 64-bit positions. Rows without this field retain the legacy 0.1 mm grid layout. |
| `corners` | 3 for triangles or 4 for quads. The number of polygons equals `t / (corners - 2)`. |
| `positionFrames` | Defaults to one. The flexible hood lead contains a closed surface followed by equally spaced angular samples using the same topology. Each frame contains all `n` points. |
| Positions | XYZ triples in viewer axes, millimetres. View each vertex as three or six uint32 words. Subtract the preceding vertex word by word modulo 2³², starting from zero and continuing across frame boundaries. Transpose the resulting `n × positionFrames` rows of bytes into 12 or 24 byte lanes. |
| Faces | Zero-based uint32 indices in source order. Delta from the preceding polygon at the same corner modulo 2³², starting from zero. Keep the words interleaved. |
| Visibility | One unsigned byte per vertex with zero padding to the next four-byte boundary. This affects shading only. |
| `shading` | For curved panels use the normal from both diagonals. The optional `corner` mode uses each corner's neighbouring edges for the cabin. Both use angle weights. |

The viewer splits quads along the first diagonal (ABC and ACD). It excludes zero-area triangles and repeated vertex-index triples from rendering and GLB, preserving the first winding. The package retains the original polygons. The GPU and glTF positions use float32 metres. Display poses and exploded offsets stay out of assembled exports. A small floating-point conversion error is distinct from uncertainty in the physical model.

## Checking a local revision

`node tests/native-geometry.mjs` checks the binary layouts using small synthetic fixtures. The optional command below also validates an all-native pair against source hashes. Supply an ordered array of records for each table in `stock-proof.json` and `series-proof.json`. The fields `points`, `faces` and `ao` are SHA-256 digests of the unencoded little-endian coordinates, uint32 indices and unpadded visibility bytes for each row.

```sh
node tests/native-geometry.mjs path/to/geometry path/to/proofs
node tests/panels.mjs path/to/geometry
node tests/engines.mjs path/to/geometry
node tests/routes.mjs path/to/geometry
node tests/riviera-cabin.mjs path/to/geometry
```

Follow the [validation guide](validation.md) for the viewer and Blender checks. Keep private evidence and local studies separate. Reference a compatible older study by its exact input hashes. Never replace those hashes to make a different assembly appear compatible.
