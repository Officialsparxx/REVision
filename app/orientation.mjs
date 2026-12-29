import { Quaternion, Vector3 } from 'three';

function shape(tag, attributes) {
  const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  return node;
}

export function createOrientation(host) {
  const svg = shape('svg', { viewBox: '-39 -39 78 78' });
  const stems = shape('g', { 'stroke-width': 2 });
  const labels = shape('g', { 'text-anchor': 'middle', 'font-size': 10, 'font-weight': 700 });
  svg.append(stems, labels);
  host.replaceChildren(svg);

  function axis(name, color, direction) {
    const line = shape('line', { stroke: color });
    const tail = shape('line', { stroke: color, opacity: 0.45, 'stroke-width': 1.5 });
    const dot = shape('circle', { fill: color, stroke: 'none', opacity: 0.65, r: 2.5 });
    stems.append(tail, dot, line);
    const badge = shape('g', {});
    const text = shape('text', { y: 3.5, fill: '#101622', stroke: 'none' });
    text.textContent = name;
    badge.append(shape('circle', { r: 8.5, fill: color, stroke: '#16233744', 'stroke-width': 1 }), text);
    labels.append(badge);
    return { direction, line, tail, dot, badge, point: new Vector3() };
  }

  // Installed axes mapped to the viewer's world coordinates, as in stage.xyz().
  const axes = [
    axis('X', '#ff7076', new Vector3(1, 0, 0)),
    axis('Y', '#64e7ab', new Vector3(0, 0, -1)),
    axis('Z', '#73baff', new Vector3(0, 1, 0)),
  ];
  stems.append(shape('circle', { r: 2.5, fill: '#cdd5df', stroke: 'none' }));
  const previous = new Quaternion(0, 0, 0, 0);
  const inverse = new Quaternion();
  const offset = new Vector3();
  return (camera) => {
    if (previous.equals(camera.quaternion)) return;
    previous.copy(camera.quaternion);
    inverse.copy(previous).invert();
    for (const { direction, line, tail, dot, point } of axes) {
      point.copy(direction).applyQuaternion(inverse).multiplyScalar(29);
      point.y *= -1;
      line.setAttribute('x2', point.x);
      line.setAttribute('y2', point.y);
      tail.setAttribute('x2', -point.x);
      tail.setAttribute('y2', -point.y);
      dot.setAttribute('cx', -point.x);
      dot.setAttribute('cy', -point.y);
    }

    // Only labels move when two tips coincide. Keep the projected stems exact.
    for (let i = 0; i < axes.length; i++) {
      for (let j = 0; j < i; j++) {
        const a = axes[i].point,
          b = axes[j].point;
        const distance = offset.subVectors(a, b).setZ(0).length();
        if (distance >= 18) continue;
        if (distance < 0.001) offset.set(1, 0, 0);
        offset.setLength((18 - distance) / 2);
        a.add(offset);
        b.sub(offset);
      }
    }
    for (const { badge, point } of axes) badge.setAttribute('transform', `translate(${point.x} ${point.y})`);
  };
}
