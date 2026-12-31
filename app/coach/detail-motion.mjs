import { Quaternion, Vector3 } from 'three';
import { xyz } from '../coordinates.mjs';
import { detailLayer, showBody } from './detail-parts.mjs';
import { poseDoors } from './riviera-doors.mjs';

const xAxis = new Vector3(1, 0, 0);
const rotation = (angle) => new Quaternion().setFromAxisAngle(xAxis, angle);
const vector = (a, n) => Array.isArray(a) && a.length === n && a.every(Number.isFinite);

// Some older packs contain a shell without the linkage data. Never guess a
// hinge, or discard the high-detail shell just because a control is missing.
export function availableMotion({ hood, deck }) {
  const mounts = (rig) => vector(rig?.base, 3) && vector(rig?.top, 3);
  return {
    hood: mounts(hood) && vector(hood.pivot, 3) && Number.isFinite(hood.range) && hood.range > 0,
    trunk:
      mounts(deck) &&
      vector(deck.long, 3) &&
      vector(deck.short, 3) &&
      Array.isArray(deck.samples) &&
      deck.samples.length === 101 &&
      deck.samples.every((s) => vector(s, 7)),
  };
}

function around(pivot, quaternion, target = pivot) {
  return { quaternion, position: target.clone().sub(pivot.clone().applyQuaternion(quaternion)) };
}

// Each strut has two telescoping sections. One end stays on the body, the
// other follows its panel. The source stores the left-hand mounts only.
function struts(poses, rig, panel, fixed, moving) {
  for (const [side, sign] of [
    ['L', 1],
    ['R', -1],
  ]) {
    const base = xyz(...rig.base),
      top = xyz(...rig.top);
    base.x *= sign;
    top.x *= sign;
    const end = top.clone().applyQuaternion(panel.quaternion).add(panel.position);
    const alignment = new Quaternion().setFromUnitVectors(
      top.clone().sub(base).normalize(),
      end.clone().sub(base).normalize()
    );
    poses.set(fixed + side, around(base, alignment));
    poses.set(moving + side, around(top, alignment, end));
  }
}

function panelPoses({ hood, deck }, cfg) {
  const poses = new Map();
  if (cfg.hood) {
    const panel = around(xyz(...hood.pivot), rotation((-hood.range * cfg.hood) / 100));
    poses.set('hood', panel);
    struts(poses, hood, panel, '01T', '01S');
  }
  if (cfg.trunk) {
    // The lid translates as well as rotating. Each integer percentage has
    // an authored solution for both arms and the latch plunger.
    const [angle, x, y, z, longAngle, shortAngle, lift] = deck.samples[cfg.trunk];
    const lid = { quaternion: rotation(angle), position: xyz(x, y, z) };
    poses.set('deck', lid);
    poses.set('longarm', around(xyz(...deck.long), rotation(longAngle)));
    poses.set('shortarm', around(xyz(...deck.short), rotation(shortAngle)));
    poses.set('pop', { quaternion: new Quaternion(), position: xyz(0, 0, lift) });
    struts(poses, deck, lid, '17K', '17J');
  }
  return poses;
}

// The original sleeve samples have equal angular spacing. The first sample
// is the base geometry, so all target weights are exactly zero when closed.
function flexLead(group, percent) {
  for (const mesh of group.children) {
    const weights = mesh.morphTargetInfluences;
    if (!weights?.length) throw Error('Missing hood lead poses.');
    const frame = percent * weights.length / 100;
    for (let i = 0; i < weights.length; i++)
      weights[i] = Math.max(0, 1 - Math.abs(frame - (i + 1)));
  }
}

// Start from the authored coordinates on every input, including a return to
// exact identity at 0%. Scene transforms and pose weights leave the buffers assembled.
export function poseBody(groups, stock, cfg, shared) {
  const poses = panelPoses(stock, cfg);
  const gap = cfg.spread / 100;
  for (const g of groups) {
    const { zone, motion, piece } = g.userData;
    // The trunk cable has only a closed pose. The hood lead has no authored
    // shape connecting an artificially separated panel to the car.
    g.visible = showBody(g.userData, cfg, shared) &&
      !(cfg.trunk && motion === 'cable') && !(gap && motion === '01Y');
    // Restore even a hidden family when closing or reassembling.
    if (!cfg.doorL && !cfg.doorR) poseDoors(g, cfg);
    if (!g.visible) continue;
    if (motion === '01Y') flexLead(g, cfg.hood || 0);
    const pose = poses.get(motion);
    if (pose) {
      g.position.copy(pose.position);
      g.quaternion.copy(pose.quaternion);
    } else {
      g.position.set(0, 0, 0);
      g.quaternion.identity();
    }
    if (cfg.doorL || cfg.doorR) poseDoors(g, cfg);
    if (!gap) continue;
    const part = detailLayer(zone, piece, motion, cfg);
    if ((part === 'nose' || part === 'plate') && zone !== 'frontbar') g.position.z += 0.85 * gap;
    if (part === 'tail' && zone !== 'rearbar') g.position.z -= 0.85 * gap;
    if (motion === 'hood') g.position.y += gap * 0.54;
    if (motion === 'deck') g.position.y += gap * (piece === 'spoiler' ? 0.73 : 0.44);
    if (part === 'cover') g.position.y += gap * 0.38;
    if (piece === 'lenses') g.position.z += gap * 0.4;
    if (zone === 'wheel.V25' || (zone === 'stock.rolling' && /^[FR][LR]$/.test(motion)))
      g.position.x += (motion.endsWith('L') ? 1 : -1) * gap * 0.44;
  }
}
