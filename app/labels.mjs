// Compact diagrams can project several dimension lines onto the same point.
// Keep labels in the viewport without moving the surveyed or nominal coordinates.
const clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
export function placeLabels(items, width, height, top, bottom, avoid) {
  const placed = [];
  for (const item of items) {
    const { x, y, w, h } = item,
      dx = w / 2 + 6,
      dy = h / 2 + 3;
    const baseX = clamp(x, dx, width - dx),
      baseY = clamp(y, dy + top, height - bottom - dy);
    let best,
      score = Infinity;
    const xs = [0, -1, 1, -2, 2].map((i) => baseX + i * (w + 8));
    if (avoid) {
      xs.push(avoid.x - avoid.r - w / 2 - 15, avoid.x + avoid.r + w / 2 + 15);
    }
    for (const px of xs) {
      for (const iy of [0, -1, 1, -2, 2, -3, 3, -4, 4, -5, 5, -6, 6]) {
        const cx = clamp(px, dx, width - dx),
          cy = clamp(baseY + iy * (h + 5), dy + top, height - bottom - dy);
        const clashes = placed.reduce(
          (n, b) =>
            n + Number(Math.abs(cx - b.cx) < (w + b.w) / 2 + 4 && Math.abs(cy - b.cy) < (h + b.h) / 2 + 3),
          0
        );
        // Prefer a leader outside the projected circle when the screen permits.
        // On a phone, keep a short leader rather than covering the opposite side.
        let penalty = 0;
        if (avoid) {
          const gap = Math.hypot(
            Math.max(0, Math.abs(cx - avoid.x) - w / 2),
            Math.max(0, Math.abs(cy - avoid.y) - h / 2)
          );
          const room = Math.min(avoid.x, width - avoid.x) - avoid.r;
          penalty =
            room >= w + 22
              ? gap < avoid.r + 6
                ? 10000
                : 0
              : Math.min(115, Math.max(0, avoid.r + 8 - gap) * 2.6);
        }
        const cost = clashes * 1e6 + Math.hypot(cx - x, cy - y) + penalty;
        if (cost < score) {
          score = cost;
          best = { ...item, cx, cy };
        }
        if (score === 0) break;
      }
      if (score === 0) break;
    }
    placed.push(best);
  }
  return placed;
}
