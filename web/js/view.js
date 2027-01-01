// Everything you see: Cedar Pass, its plants and sky, and the cars. Follows Level.cs and CarVisual.cs.
import * as THREE from '../lib/three.module.js';
import { GLTFLoader } from '../lib/GLTFLoader.js';

// Fog and film response as in Godot: fog thickens evenly with distance and comes before the tone curve.
THREE.ShaderChunk.tonemapping_fragment = `
  #ifdef USE_FOG
    gl_FragColor.rgb = mix(gl_FragColor.rgb, fogColor, 1.0 - exp(-fogDensity * vFogDepth));
  #endif
  ` + THREE.ShaderChunk.tonemapping_fragment;
THREE.ShaderChunk.fog_fragment = '';
THREE.ShaderChunk.tonemapping_pars_fragment = THREE.ShaderChunk.tonemapping_pars_fragment.replace(/vec3 CustomToneMapping\([^}]*\}/, `
  vec3 film(vec3 c) { return ((c * (0.88 * c + 0.06) + 0.002) / (c * (0.88 * c + 0.6) + 0.06)) - 0.0333333; }
  vec3 CustomToneMapping(vec3 color) { return clamp(film(color) / film(vec3(3.0)), 0.0, 1.0); }`);

const loader = new GLTFLoader();
// Pictures load as <img>, because the page's security rules do not let a script fetch blob: addresses.
loader.register(parser => { parser.textureLoader = new THREE.TextureLoader(parser.options.manager); return { name: 'plain_images' }; });
const open = async buffer => (await loader.parseAsync(buffer, '')).scene;

const PRIORITY = [['canopy', 4], ['skid', 3], ['paint', 2], ['wear', 1]];
const SHOW = [20, 50, 120];                       // where each of a car's detail levels gives way to the next
const TREES = 170, PLANTS = 130;

export class View {
  constructor(canvas) {
    const r = this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
    r.toneMapping = THREE.CustomToneMapping;
    r.shadowMap.enabled = true;
    r.shadowMap.type = THREE.PCFShadowMap;
    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(65, 1, .2, 3000);
    this.crowds = [];
    this.hidden = null;
    this.cars = new Map();
    this.quality = Math.min(devicePixelRatio || 1, 2);
    this.resize();
    addEventListener('resize', () => this.resize());
  }

  resize() {
    this.renderer.setPixelRatio(this.quality);
    this.renderer.setSize(innerWidth, innerHeight, false);
    this.camera.aspect = innerWidth / innerHeight;
    this.camera.updateProjectionMatrix();
  }

  /** files maps a name to the bytes of its GLB, and sky is a loaded picture. */
  async load(data, files, sky) {
    const scene = this.scene, color = (r, g, b) => new THREE.Color().setRGB(r / 255, g / 255, b / 255, THREE.SRGBColorSpace);
    sky.colorSpace = THREE.SRGBColorSpace;
    sky.mapping = THREE.EquirectangularReflectionMapping;
    scene.fog = new THREE.FogExp2(color(...data.haze), data.fog * .6);
    const dome = new THREE.Mesh(new THREE.SphereGeometry(2500, 48, 24), new THREE.MeshBasicMaterial({ map: sky, side: THREE.BackSide, fog: false, depthWrite: false }));
    dome.scale.x = -1;
    dome.rotation.y = Math.PI / 2;
    dome.renderOrder = -10;
    dome.frustumCulled = false;
    scene.add(this.dome = dome);
    const pmrem = new THREE.PMREMGenerator(this.renderer);
    scene.environment = pmrem.fromEquirectangular(sky).texture;
    scene.environmentIntensity = .3;

    // Godot's light strengths, times pi because three.js divides by it, then adjusted by eye and measurement to match.
    scene.add(new THREE.AmbientLight(new THREE.Color(.80, .88, 1).convertSRGBToLinear(), data.ambient * .72 * Math.PI));
    const sun = this.sun = new THREE.DirectionalLight(new THREE.Color(1, .95, .86).convertSRGBToLinear(), data.sunlight * 1.7 * Math.PI);
    sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048);
    sun.shadow.bias = -.0006;
    sun.shadow.normalBias = .03;
    Object.assign(sun.shadow.camera, { left: -26, right: 26, top: 26, bottom: -26, near: 1, far: 120 });
    this.toSun = new THREE.Vector3(...data.sun).multiplyScalar(60);
    scene.add(sun, sun.target);

    const level = await open(files.level), made = new Map();
    level.traverse(m => {
      if (!m.isMesh) return;
      m.material = this.scenery(m.material, made);
      m.receiveShadow = /^(road|side|overlay)/.test(m.name) || /^(road|side|overlay)/.test(m.parent.name);
      m.renderOrder = m.material.renderPriority;
      m.matrixAutoUpdate = false;
    });
    scene.add(level);
    this.plant(data.planting, await open(files.plants), made);
    this.models = {};
    for (const [name, buffer] of Object.entries(files)) if (name !== 'level' && name !== 'plants') this.models[name] = await open(buffer);
  }

  /** The level's light is mostly baked into its vertex colors. The sun and the sky's blue come on top. */
  scenery(from, made) {
    if (made.has(from.name)) return made.get(from.name);
    const over = from.name.startsWith('overlay_'), leaf = from.alphaTest > 0;
    const m = new THREE.MeshLambertMaterial({ name: from.name, map: from.map, color: from.color, vertexColors: true, side: from.side });
    if (m.map) m.map.anisotropy = Math.min(8, this.renderer.capabilities.getMaxAnisotropy());
    if (over) Object.assign(m, { transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -2 });
    if (leaf) Object.assign(m, { alphaTest: .4, alphaToCoverage: true });
    if (from.name.startsWith('glow_')) m.emissive = from.color.clone().multiplyScalar(.5);
    m.renderPriority = over ? 1 + (PRIORITY.find(p => from.name.includes(p[0]))?.[1] ?? 0) : 0;
    made.set(from.name, m);
    return m;
  }

  plant(groups, library, made) {
    const kinds = new Map();
    for (const node of library.children) {
      const parts = [];
      node.traverse(m => m.isMesh && parts.push(m));
      kinds.set(node.name, parts);
    }
    const place = new THREE.Matrix4(), turn = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), tint = new THREE.Color();
    const crowd = (plant, at, begin, end) => {
      const n = at.length / 8, middle = new THREE.Vector3();
      for (let i = 0; i < n; i++) middle.add(new THREE.Vector3(at[i * 8], at[i * 8 + 1], at[i * 8 + 2]).divideScalar(n));
      const meshes = kinds.get(plant).map(part => {
        const many = new THREE.InstancedMesh(part.geometry, this.scenery(part.material, made), n);
        for (let i = 0, k = 0; i < n; i++, k += 8) {
          many.setMatrixAt(i, place.compose(new THREE.Vector3(at[k], at[k + 1], at[k + 2]), turn.setFromAxisAngle(up, at[k + 3]), new THREE.Vector3().setScalar(at[k + 4])));
          many.setColorAt(i, tint.setRGB(at[k + 5], at[k + 6], at[k + 7]));
        }
        many.computeBoundingSphere();
        many.matrixAutoUpdate = false;
        this.scene.add(many);
        return many;
      });
      this.crowds.push({ meshes, middle, begin, end });
    };
    for (const { plant, at } of groups) {
      if (plant.includes('_tree')) {
        crowd(plant, at, 0, TREES);
        crowd(plant.replace('_tree', '_card'), at, TREES, Infinity);
      } else crowd(plant, at, 0, plant.includes('_card') ? Infinity : plant === 'tuft' ? PLANTS : PLANTS * 1.6);
    }
  }

  /** Builds the models for a new race. */
  lineUp(entrants) {
    for (const v of this.cars.values()) this.scene.remove(v.root);
    this.cars.clear();
    for (const e of entrants) this.cars.set(e, new CarView(this.models[e.model], this.models[e.driver], e));
    for (const v of this.cars.values()) this.scene.add(v.root);
  }

  /** t is how far the picture is between the last two ticks, 0 to 1. */
  draw(t, delta, focus) {
    this.aim(this.camera, t, delta, focus);
    this.renderer.render(this.scene, this.camera);
  }

  /** Gets everything ready to be seen by one camera. With several, only the first gets a delta. */
  aim(camera, t, delta, focus) {
    const eye = camera.position;
    for (const v of this.cars.values()) v.update(t, delta, eye);
    if (this.hidden) this.cars.get(this.hidden).root.visible = false;        // the camera sits in it
    for (const c of this.crowds) {
      const far = c.middle.distanceTo(eye), on = far >= c.begin && far < c.end;
      for (const m of c.meshes) m.visible = on;
    }
    this.dome.position.copy(eye);
    this.sun.target.position.copy(focus);
    this.sun.position.copy(focus).add(this.toSun);
  }
}

const HUBS = ['wheel_fl', 'wheel_fr', 'wheel_rl', 'wheel_rr'];

class CarView {
  constructor(model, driver, entrant) {
    this.entrant = entrant;
    this.root = new THREE.Group();
    const car = model.clone(true);
    car.rotation.y = Math.PI;                       // the models' noses point to +Z, the game drives towards -Z
    this.root.add(car);
    const person = driver.clone(true);
    car.getObjectByName('seat_driver').add(person);
    this.levels = [[], [], [], []];
    this.brake = null;
    car.traverse(m => {
      const level = /_lod(\d)/.exec(m.name);
      if (level) this.levels[level[1]].push(m);
      if (!m.isMesh) return;
      m.castShadow = true;
      const name = m.name + ' ' + m.parent.name;
      if (name.includes('lamps_head')) m.material.emissiveIntensity = 0;
      else if (name.includes('lamps_brake')) m.material = this.brake ??= m.material.clone();      // or one car braking would light up every car
      else if (m.material.name === 'glass') m.castShadow = false;
    });
    if (!/_lod/.test(person.children[0]?.name ?? '')) this.person = person;
    this.hubs = HUBS.map(name => {
      const hub = car.getObjectByName(name);
      return { hub, rest: hub.position.clone(), wheels: hub.children.map(w => ({ w, was: w.quaternion.clone() })), angle: 0 };
    });
    if (entrant.name !== 'You' && !entrant.plain) this.root.add(this.tag = nameTag(entrant.name, entrant.color));
  }

  update(t, delta, eye) {
    const { car } = this.entrant;
    this.root.visible = !this.entrant.parked;         // off the road until it is needed
    if (!this.root.visible) return;
    this.root.position.lerpVectors(car.before, car.at, t);
    this.root.quaternion.slerpQuaternions(car.turnedBefore, car.turned, t);
    const far = this.root.position.distanceTo(eye), level = SHOW.filter(d => far >= d).length;
    this.levels.forEach((parts, i) => { for (const p of parts) p.visible = i === level; });
    if (this.person) this.person.visible = level < 3;
    this.brake.emissiveIntensity = car.brake > .2 ? 4 : 0;
    this.hubs.forEach((h, i) => {
      const locked = i >= 2 && car.handbrake;
      h.angle = (h.angle + (locked ? 0 : car.speed / .3) * delta) % (Math.PI * 2);
      h.hub.position.y = h.rest.y + car.travel[i] - .125;
      if (i < 2) h.hub.rotation.y = -car.steer * .56;
      spin.setFromAxisAngle(across, h.angle);
      for (const { w, was } of h.wheels) w.quaternion.multiplyQuaternions(spin, was);
    });
    if (this.tag) {
      this.tag.visible = far > 8 && far < 90;
      this.tag.position.copy(this.root.worldToLocal(up.copy(this.root.position).setY(this.root.position.y + 2.1)));
    }
  }
}
const spin = new THREE.Quaternion(), across = new THREE.Vector3(1, 0, 0), up = new THREE.Vector3();

function nameTag(text, color) {
  const c = document.createElement('canvas'), g = c.getContext('2d');
  c.width = 256; c.height = 96;
  Object.assign(g, { font: '72px "Barlow Condensed"', textAlign: 'center', textBaseline: 'middle', lineWidth: 12, lineJoin: 'round', strokeStyle: '#0b0c10', fillStyle: color });
  g.strokeText(text, 128, 50);
  g.fillText(text, 128, 50);
  const map = new THREE.CanvasTexture(c);
  map.colorSpace = THREE.SRGBColorSpace;
  const tag = new THREE.Sprite(new THREE.SpriteMaterial({ map, toneMapped: false, fog: false, depthWrite: false }));
  tag.scale.set(1.6, .6, 1);
  tag.renderOrder = 20;
  return tag;
}
