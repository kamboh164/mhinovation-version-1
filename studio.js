/* Interactive box studio. Uses the Blender-built, hinged models in models/studio-models.js. */
window.MHStudio = (canvas, initial) => {
  const T = window.THREE, MODELS = window.MH_MODELS;
  if (!T || !MODELS) throw new Error('3D files missing');
  const renderer = new T.WebGLRenderer({ canvas, alpha: true, antialias: true });
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, 2)); renderer.shadowMap.enabled = true; renderer.shadowMap.type = T.PCFSoftShadowMap;
  const scene = new T.Scene(), camera = new T.PerspectiveCamera(28, 1, .1, 60);

  // Softbox studio for reflections
  const env = new T.Scene(); env.background = new T.Color(.62, .62, .64);
  const card = (x, y, z, w, h, power) => { const m = new T.Mesh(new T.PlaneGeometry(w, h), new T.MeshBasicMaterial({ color: new T.Color(power, power, power), side: T.DoubleSide })); m.position.set(x, y, z); m.lookAt(0, 0, 0); env.add(m); };
  card(-5, 5, 4, 4, 4, 5); card(6, 3, 2, 2, 6, 3); card(0, 7, -3, 8, 2, 3); card(0, -6, 0, 12, 12, .35);
  const pm = new T.PMREMGenerator(renderer); scene.environment = pm.fromScene(env, .03).texture; pm.dispose();
  const key = new T.DirectionalLight(0xffffff, 2.1); key.position.set(-3.2, 6, 4.2); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.radius = 7; key.shadow.bias = -.0004; key.shadow.normalBias = .02;
  Object.assign(key.shadow.camera, { left: -4, right: 4, top: 4, bottom: -4, near: 1, far: 16 }); scene.add(key);
  const ground = new T.Mesh(new T.PlaneGeometry(40, 40), new T.ShadowMaterial({ opacity: .13 })); ground.rotation.x = -Math.PI / 2; ground.position.y = -.004; ground.receiveShadow = true; scene.add(ground);
  const turntable = new T.Group(); scene.add(turntable);

  const bytes = (b64, Type) => new Type(Uint8Array.from(atob(b64), c => c.charCodeAt(0)).buffer);
  const materials = {}; const material = slot => materials[slot] ||= new T.MeshPhysicalMaterial({ side: T.FrontSide });
  const built = {};
  function build(style) {
    if (built[style]) return built[style];
    const data = MODELS[style], root = new T.Group(), nodes = {};
    for (const [name, n] of Object.entries(data.nodes)) { const g = nodes[name] = new T.Group(); g.position.set(...n.at); g.userData = { anim: n.anim, home: g.position.clone() }; (n.parent ? nodes[n.parent] : root).add(g); }
    for (const p of data.parts) {
      const b = new T.InterleavedBuffer(bytes(p.v, Float32Array), 8), g = new T.BufferGeometry();
      g.setAttribute('position', new T.InterleavedBufferAttribute(b, 3, 0)); g.setAttribute('normal', new T.InterleavedBufferAttribute(b, 3, 3)); g.setAttribute('uv', new T.InterleavedBufferAttribute(b, 2, 6));
      g.setIndex(new T.BufferAttribute(bytes(p.i, Uint16Array), 1));
      const m = new T.Mesh(g, material(p.slot)); m.castShadow = m.receiveShadow = true; nodes[p.node].add(m);
    }
    return built[style] = { root, nodes };
  }

  // Artwork, drawn live so the visitor's own name appears on the box
  const faces = { mailer: { top: [2.4, 1.7], front: [2.4, .67] }, rigid: { top: [1.9, 1.9], front: [1.9, .36] }, retail: { top: [1.2, .8], front: [1.2, 1.9] }, sleeve: { top: [2.3, 1.5], front: [2.3, .6] } };
  const inks = { '#c8a574': ['#151515', '#e5007d', '#151515'], '#00a3da': ['#ffffff', '#ffc61e', '#e5007d'], '#e5007d': ['#ffffff', '#ffc61e', '#00a3da'], '#ffc61e': ['#151515', '#e5007d', '#00a3da'], '#171717': ['#ffffff', '#00a3da', '#e5007d'] };
  const KRAFT = '#c8a574';
  function draw([fw, fh], bg, ink, text, { arcs = true, label = true, foil = false } = {}, mask = false) {
    const px = 1024 / Math.max(fw, fh), c = document.createElement('canvas'), w = c.width = Math.round(fw * px), h = c.height = Math.round(fh * px), x = c.getContext('2d');
    x.fillStyle = mask ? '#000' : bg; x.fillRect(0, 0, w, h);
    const use = i => x.fillStyle = mask ? '#fff' : foil ? '#e2b04a' : ink[i];
    const wide = w > h * 2, tall = h > w * 1.3;
    if (arcs) {
      const r = tall ? w * .78 : Math.min(h * 1.0, w * .55), ring = (k0, k1, i) => { use(i); x.beginPath(); x.arc(w, h, r * k0, Math.PI, 1.5 * Math.PI); x.arc(w, h, r * k1, 1.5 * Math.PI, Math.PI, true); x.fill(); };
      ring(1, .8, 1); ring(.68, .48, 2); ring(.36, 0, 0);
    }
    if (label && text) {
      use(0); let size = wide ? h * .46 : tall ? w * .3 : h * .2; const words = tall ? text.split(/\s+/) : [text]; const room = w * (wide ? .6 : .84);
      x.font = `700 ${size}px Oswald, "Arial Narrow", sans-serif`; const widest = Math.max(...words.map(t => x.measureText(t).width)); if (widest > room) size *= room / widest;
      x.font = `700 ${size}px Oswald, "Arial Narrow", sans-serif`; x.textBaseline = 'alphabetic';
      words.forEach((t, i) => x.fillText(t, w * .07, (wide ? h / 2 + size * .36 : w * .07 + size * .9) + i * size * 1.08));
    }
    const t = new T.CanvasTexture(c); t.anisotropy = 8; if (!mask) t.colorSpace = T.SRGBColorSpace; return t;
  }

  let state = { ...initial }, current, open = 0, spin = { yaw: -.62, pitch: .42 }, size = { r: 2, y: .6 };
  const ROUGH = { matte: .62, natural: .95, gloss: .6, foil: .55 };
  function paint() {
    const { color, finish, print, style } = state, text = state.text.trim().toUpperCase(), stock = style === 'rigid' ? '#f6efe2' : KRAFT;
    const outside = print === 'full' ? color : stock, ink = print === 'full' ? inks[color] : print === 'minimal' && color !== KRAFT ? [color === '#ffc61e' ? '#151515' : color, color, '#151515'] : inks[KRAFT];
    const inside = print === 'inside' ? (color === KRAFT ? '#e5007d' : color) : style === 'mailer' ? '#e2c69c' : '#f6efe2';
    for (const [slot, m] of Object.entries(materials)) {
      for (const k of ['map', 'metalnessMap', 'roughnessMap', 'clearcoatMap']) { if (k !== 'roughnessMap') m[k]?.dispose(); m[k] = null; }
      const [kind, face] = slot.split(':'), dims = faces[style][face], inner = kind === 'inner', out = kind === 'outer';
      m.color.set(slot === 'edge' ? (style === 'mailer' ? '#a9814f' : style === 'rigid' ? outside : inside) : inner ? inside : outside); m.metalness = 0; m.roughness = inner || slot === 'edge' ? .85 : ROUGH[finish]; m.clearcoat = 0; m.clearcoatRoughness = .06; m.sheen = out && finish === 'natural' ? .35 : 0; m.sheenRoughness = .6; m.envMapIntensity = .8;
      if (out && dims) {
        const opt = { foil: finish === 'foil', arcs: print === 'full', label: !(face === 'front' && style === 'rigid') };
        m.color.set('#fff'); m.map = draw(dims, outside, ink, text, opt);
        if (finish === 'gloss') { m.clearcoat = 1; m.clearcoatMap = draw(dims, outside, ink, text, opt, true); }
        if (finish === 'foil') { m.metalness = 1; m.metalnessMap = draw(dims, outside, ink, text, opt, true); m.envMapIntensity = .9; m.roughness = .36; }
      } else if (inner && face && print === 'inside') { m.color.set('#fff'); m.map = draw(faces[style].top, inside, inks[inside] || inks['#e5007d'], 'HELLO.'); }
      m.needsUpdate = true;
    }
  }
  function pose(t) {
    for (const g of Object.values(current.nodes)) { const a = g.userData.anim; if (!a) continue;
      if (a.axis) g.rotation.set(...a.axis.map(v => v * a.deg * Math.PI / 180 * t)); else g.position.copy(g.userData.home).addScaledVector(new T.Vector3(...a.move), t); }
  }
  function measure() { // frame the box at its largest so opening never jumps out of view
    current.root.position.set(0, 0, 0); turntable.rotation.y = 0; const box = new T.Box3();
    for (const t of [0, .5, 1]) { pose(t); turntable.updateMatrixWorld(true); box.union(new T.Box3().setFromObject(turntable)); }
    const c = box.getCenter(new T.Vector3()), s = box.getSize(new T.Vector3()); current.root.position.set(-c.x, 0, -c.z); size = { r: Math.hypot(s.x, s.z) / 2, h: s.y, y: c.y }; pose(open);
  }
  function swap() { turntable.clear(); current = build(state.style); turntable.add(current.root); measure(); }

  let queued = false, last = 0; const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const invalidate = () => { if (!queued) { queued = true; requestAnimationFrame(frame); } };
  function frame(now) {
    queued = false; const dt = Math.min(.05, (now - last) / 1000 || .016); last = now; const goal = state.open ? 1 : 0;
    if (open !== goal) { open = calm ? goal : open + (goal - open) * (1 - Math.exp(-dt * 5)); if (Math.abs(goal - open) < .002) open = goal; pose(open); }
    turntable.rotation.y = spin.yaw;
    const vf = camera.fov * Math.PI / 360, hf = Math.atan(Math.tan(vf) * camera.aspect), dist = Math.max((size.h / 2 + size.r * .42) / Math.sin(vf), size.r / Math.sin(hf)) * 1.14;
    camera.position.set(0, size.y * .76 + Math.sin(spin.pitch) * dist, Math.cos(spin.pitch) * dist); camera.lookAt(0, size.y * .72, 0);
    renderer.render(scene, camera); if (open !== goal) invalidate();
  }
  new ResizeObserver(() => { const w = canvas.clientWidth, h = canvas.clientHeight; if (!w || !h) return; renderer.setSize(w, h, false); camera.aspect = w / h; camera.updateProjectionMatrix(); invalidate(); }).observe(canvas);

  const turn = (dx, dy) => { spin.yaw += dx; spin.pitch = Math.max(.08, Math.min(1.25, spin.pitch + dy)); invalidate(); };
  let drag = null;
  canvas.addEventListener('pointerdown', e => { drag = [e.clientX, e.clientY]; canvas.setPointerCapture(e.pointerId); });
  canvas.addEventListener('pointermove', e => { if (!drag) return; turn((e.clientX - drag[0]) * .009, (e.clientY - drag[1]) * .006); drag = [e.clientX, e.clientY]; });
  for (const t of ['pointerup', 'pointercancel']) canvas.addEventListener(t, () => drag = null);
  canvas.addEventListener('keydown', e => { const k = { ArrowLeft: [-.15, 0], ArrowRight: [.15, 0], ArrowUp: [0, .1], ArrowDown: [0, -.1] }[e.key]; if (k) { e.preventDefault(); turn(...k); } });

  swap(); paint(); invalidate();
  return { update(next) { const restyle = next.style !== state.style; state = { ...next }; if (restyle) swap(); paint(); invalidate(); } };
};
