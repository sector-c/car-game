// The ramps, speed marks and speed traps of a plan, built onto the road. Follows RallyCourse.cs.
import * as THREE from '../lib/three.module.js';
import { TRAP_LENGTH, ramp, strip } from './rally.js';

const JUMP = '#ffc93c', SPEED = '#35d0ff', TRAP = '#ff5a7a';

/** Returns a group to add to the scene. */
export function buildCourse(road, plan) {
  const all = new THREE.Group();
  const shape = ({ at, tri, uv }, material) => {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(at, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    g.setIndex(tri);
    g.computeVertexNormals();
    const m = new THREE.Mesh(g, material);
    m.receiveShadow = true;
    all.add(m);
  };
  const paint = Object.fromEntries([SPEED, TRAP].map(c => [c, new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(.7), side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -8 })]));
  const band = (from, to, left, right, color) => shape(strip(road, from, to, left, right, Math.min(4, to - from)), paint[color]);
  const post = new THREE.MeshLambertMaterial({ color: '#8d9095' }), pole = new THREE.BoxGeometry(.09, 1.5, .09), board = new THREE.BoxGeometry(1.15, .95, .05);
  const signs = (at, big, small, color) => {
    if (at < 5) return;
    const plain = new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(.5) }), face = new THREE.MeshBasicMaterial({ map: letters(big, small, color) });
    for (const side of [-1, 1]) {
      const sign = new THREE.Group(), p = road.at(at, side * (road.width(at) / 2 + .55)), stand = new THREE.Mesh(pole, post), plate = new THREE.Mesh(board, [plain, plain, plain, plain, face, plain]);
      stand.position.y = .75;
      plate.position.y = 1.85;
      sign.add(stand, plate);
      sign.position.copy(p.at);
      sign.rotation.y = -p.heading;
      all.add(sign);
    }
  };
  const wood = new THREE.MeshLambertMaterial({ map: chevrons(), side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 });
  for (const at of plan.jumps) { shape(ramp(road, at), wood); signs(at - 45, 'JUMP', '', JUMP); }
  for (const { at, kmh } of plan.marks) { band(at - .5, at + .5, -1, 1, SPEED); signs(at, kmh, 'SPEED', SPEED); }
  for (const { from, kmh } of plan.traps) {
    const to = from + TRAP_LENGTH;
    for (const s of [from, to]) band(s - .5, s + .5, -1, 1, TRAP);
    band(from, to, -1, -.94, TRAP);
    band(from, to, .94, 1, TRAP);
    signs(from, kmh, 'STAY ABOVE', TRAP);
    signs(to, 'END', 'TRAP', TRAP);
  }
  return all;
}

/** Frees what a course holds on the graphics card. */
export function dropCourse(group) {
  group.traverse(m => {
    m.geometry?.dispose();
    for (const x of [m.material ?? []].flat()) { x.map?.dispose(); x.dispose(); }
  });
  group.removeFromParent();
}

function texture(w, h, draw) {
  const c = document.createElement('canvas'), g = c.getContext('2d');
  c.width = w; c.height = h;
  draw(g);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

const letters = (big, small, color) => texture(256, 212, g => {
  g.fillStyle = color; g.fillRect(0, 0, 256, 212);
  Object.assign(g, { fillStyle: '#14161b', textAlign: 'center', textBaseline: 'middle', font: `800 ${String(big).length > 3 ? 124 : 140}px "Barlow Condensed"` });
  g.fillText(big, 128, small ? 136 : 112);
  g.font = '800 48px "Barlow Condensed"';
  g.fillText(small, 128, 40);
});

/** Yellow arrows that point along the road. */
function chevrons() {
  const t = texture(256, 256, g => {
    g.fillStyle = '#25272c'; g.fillRect(0, 0, 256, 256);
    g.fillStyle = '#b08a2a';
    for (const y of [-256, 0, 256]) {
      g.beginPath();
      for (const [x, z] of [[0, 256], [128, 128], [256, 256], [256, 364], [128, 236], [0, 364]]) g.lineTo(x, y + z);
      g.fill();
    }
  });
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
}
