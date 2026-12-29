import { Vector3 } from 'three';

// Installed coordinates in millimetres → viewer coordinates in metres.
export const xyz = (x, y, z) => new Vector3(x, z, -y).multiplyScalar(0.001);
