import { strict as assert } from 'node:assert';
import { placeLabels } from '../app/labels.mjs';

for (const width of [315, 350, 390, 680, 900, 1600]) {
  const top = 105,
    bottom = 40,
    height = 420;
  for (const [x, y] of [
    [1, 190],
    [width / 2, 200],
    [width - 3, 380],
    [0.3 * width, 5],
  ]) {
    const items = Array.from({ length: 6 }, (_, i) => ({ x, y, w: 105 + i * 3, h: 20 }));
    const out = placeLabels(items, width, height, top, bottom);
    for (const a of out) {
      assert(a.cx - a.w / 2 >= 0 && a.cx + a.w / 2 <= width, 'Label left the screen');
      assert(a.cy - a.h / 2 >= top && a.cy + a.h / 2 <= height - bottom, 'Label under controls');
      assert.equal(x, a.x);
      assert.equal(y, a.y);
      for (const b of out)
        if (a !== b) {
          assert(
            Math.abs(a.cx - b.cx) >= (a.w + b.w) / 2 || Math.abs(a.cy - b.cy) >= (a.h + b.h) / 2,
            'Overlapping labels'
          );
        }
    }
  }
}
console.log('24 overlapping label sets checked from 315 to 1,600 pixels wide.');

const bounds = { x: 450, y: 320, r: 180 };
const tags = [
  { x: 340, y: 210, w: 105, h: 22 },
  { x: 557, y: 210, w: 135, h: 22 },
  { x: 375, y: 342, w: 138, h: 22 },
];
for (const { cx, cy, w, h } of placeLabels(tags, 900, 624, 110, 85, bounds)) {
  const gap = Math.hypot(Math.max(0, Math.abs(cx - 450) - w / 2), Math.max(0, Math.abs(cy - 320) - h / 2));
  assert(gap >= 180, 'Wheel callout obscures pattern on a wide screen.');
}
