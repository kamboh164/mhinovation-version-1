(() => {
  if (window.__MH_APP_LOADED) return;
  window.__MH_APP_LOADED = true;
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
  const year = $('#year'); if (year) year.textContent = new Date().getFullYear();
  const menu = $('.menu-toggle'), nav = $('#navlinks');
  menu?.addEventListener('click', () => { const open = nav.classList.toggle('open'); menu.setAttribute('aria-expanded', String(open)); menu.setAttribute('aria-label', open ? 'Close menu' : 'Open menu'); menu.textContent = open ? '×' : '☰'; });
  $$('.navlinks a').forEach(link => link.addEventListener('click', () => { nav?.classList.remove('open'); menu?.setAttribute('aria-expanded', 'false'); if (menu) { menu.textContent = '☰'; menu.setAttribute('aria-label', 'Open menu'); } }));
  $$('.faq-q').forEach(button => button.addEventListener('click', () => { const open = button.getAttribute('aria-expanded') === 'true'; button.setAttribute('aria-expanded', String(!open)); button.nextElementSibling?.classList.toggle('open', !open); }));
  let toastTimer; function toast(message) { const el = $('.toast'); if (!el) return; el.textContent = message; el.classList.add('show'); clearTimeout(toastTimer); toastTimer = setTimeout(() => el.classList.remove('show'), 3000); }
  const hero = $('#heroImage'); if (hero) hero.src = 'assets/hero-packaging.jpg';
  const imageMap = ['assets/packaging-mailer.jpg', 'assets/packaging-unboxing.jpg', 'assets/packaging-carton.jpg', 'assets/packaging-retail.jpg', 'assets/packaging-retail.jpg', 'assets/packaging-unboxing.jpg'];
  const showcaseCards = $$('.showcase-card');
  $$('.filter').forEach(button => button.addEventListener('click', () => { $$('.filter').forEach(item => item.classList.toggle('active', item === button)); const filter = button.dataset.filter; showcaseCards.forEach(card => card.hidden = filter !== 'all' && card.dataset.category !== filter); }));

  const canvas = $('#boxCanvas');
  let currentColor = '#00a9dc', currentStyle = 'mailer', currentFinish = 'matte', currentPrint = 'full', model = null;
  const finishNames = { matte: 'Matte Lamination', natural: 'Soft Touch', gloss: 'Spot UV Gloss', foil: 'Foil Stamping' };
  function updateSummary() { const name = ({mailer:'Mailer Box',rigid:'Rigid Box',retail:'Tuck Top Carton',sleeve:'Sleeve'})[currentStyle]; const summary = $('#finishSummary'); if (summary) summary.textContent = `${name} + ${finishNames[currentFinish]}`; }
  function fallback(canvasEl) {
    if (!canvasEl) return null;
    const ctx = canvasEl.getContext('2d'); let angle = -.45, dragging = false, lastX = 0;
    const draw = () => { const w = canvasEl.clientWidth || 360, h = canvasEl.clientHeight || 240, dpr = Math.min(devicePixelRatio || 1, 2); if (canvasEl.width !== w*dpr || canvasEl.height !== h*dpr) { canvasEl.width=w*dpr; canvasEl.height=h*dpr; } ctx.setTransform(dpr,0,0,dpr,0,0); ctx.clearRect(0,0,w,h); const cx=w/2, cy=h*.49, size=Math.min(w,h)*.26, c=Math.cos(angle), s=Math.sin(angle); const points=[[-1,-.7],[1,-.7],[1,.7],[-1,.7]].map(([x,y])=>[cx+(x*c-y*s)*size*1.25,cy+(x*s+y*c)*size*.7]); const height=currentStyle==='retail'?1.7:currentStyle==='sleeve'?1.05:1.35; const lower=points.map(([x,y])=>[x,y+size*height]); const shade=(hex,f)=>{let n=parseInt(hex.slice(1),16);return '#'+[n>>16,(n>>8)&255,n&255].map(v=>Math.round(v*f).toString(16).padStart(2,'0')).join('')}; ctx.fillStyle='#0002';ctx.beginPath();ctx.ellipse(cx,cy+size*1.25,size*1.55,size*.24,0,0,7);ctx.fill();
      const poly=(pts,color)=>{ctx.beginPath();pts.forEach((p,i)=>i?ctx.lineTo(p[0],p[1]):ctx.moveTo(p[0],p[1]));ctx.closePath();ctx.fillStyle=color;ctx.fill();ctx.strokeStyle='#0002';ctx.stroke();};
      poly([points[0],points[3],lower[3],lower[0]],shade(currentColor,.68));poly([points[1],points[2],lower[2],lower[1]],shade(currentColor,.82));poly([points[0],points[1],points[2],points[3]],currentColor);
      if(currentStyle==='mailer'||currentStyle==='rigid'){poly([points[0],[cx,cy-size*.76],points[1],[cx,cy-size*.25]],shade(currentColor,.92));}
      if(currentPrint!=='minimal'){ctx.save();ctx.translate(cx,cy+size*.25);ctx.fillStyle=currentFinish==='natural'?'#242424':'#fff';ctx.font=`700 ${Math.max(10,size*.13)}px Poppins,Arial`;ctx.textAlign='center';ctx.fillText('MH INNOVATION',0,0);ctx.restore();}
      if(currentFinish==='foil'){ctx.strokeStyle='#ffc629';ctx.lineWidth=3;ctx.beginPath();ctx.moveTo(cx-size*.5,cy);ctx.lineTo(cx+size*.45,cy);ctx.stroke();}
    };
    const resize = new ResizeObserver(draw); resize.observe(canvasEl); draw(); canvasEl.addEventListener('pointerdown',e=>{dragging=true;lastX=e.clientX;canvasEl.setPointerCapture(e.pointerId)});canvasEl.addEventListener('pointermove',e=>{if(dragging){angle+=(e.clientX-lastX)*.014;lastX=e.clientX;draw()}});canvasEl.addEventListener('pointerup',()=>dragging=false);canvasEl.addEventListener('pointercancel',()=>dragging=false);
    return {refresh:draw};
  }
  function initThree() {
    if (!canvas) return;
    if (!window.THREE) { model=fallback(canvas); return; }
    try {
      const T=window.THREE, scene=new T.Scene(), camera=new T.PerspectiveCamera(34,1,.1,100); camera.position.set(4.3,3.1,5.2);
      const renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true}); renderer.setPixelRatio(Math.min(devicePixelRatio||1,2)); renderer.outputColorSpace=T.SRGBColorSpace; renderer.shadowMap.enabled=true;
      scene.add(new T.HemisphereLight(0xffffff,0x5e5a52,2.1)); const key=new T.DirectionalLight(0xffffff,3); key.position.set(-3,5,4); key.castShadow=true; scene.add(key);
      const ground=new T.Mesh(new T.PlaneGeometry(25,25),new T.ShadowMaterial({opacity:.13}));ground.rotation.x=-Math.PI/2;ground.position.y=-1.03;ground.receiveShadow=true;scene.add(ground);
      const root=new T.Group();scene.add(root);const colorMat=new T.MeshStandardMaterial({color:currentColor,roughness:.62});const sideMat=new T.MeshStandardMaterial({color:currentColor,roughness:.65});const inkMat=new T.MeshStandardMaterial({color:0xffffff,roughness:.5});let body,lid,band,mark;
      function rebuild(){while(root.children.length){const item=root.children.pop();item.geometry?.dispose();if(item.material&&!Array.isArray(item.material))item.material.dispose();}const dimensions=currentStyle==='retail'?[1.45,1.85,1.2]:currentStyle==='sleeve'?[2.2,.9,1.5]:currentStyle==='rigid'?[2.1,1.35,1.7]:[2.1,1.3,1.7];const [w,h,d]=dimensions;const mats=[sideMat,sideMat,colorMat,colorMat,colorMat,sideMat];body=new T.Mesh(new T.BoxGeometry(w,h,d),mats);body.position.y=-.08;body.castShadow=true;root.add(body);if(currentStyle==='mailer'||currentStyle==='rigid'){lid=new T.Mesh(new T.BoxGeometry(w*1.02,.12,d*1.02),colorMat);lid.position.y=h/2;root.add(lid)}if(currentStyle==='sleeve'){band=new T.Mesh(new T.BoxGeometry(w*.32,h*1.02,d*1.02),new T.MeshStandardMaterial({color:0xf4f1e9}));band.position.y=-.08;root.add(band)}const text=document.createElement('canvas');text.width=512;text.height=256;const c=text.getContext('2d');c.clearRect(0,0,512,256);c.fillStyle=currentFinish==='foil'?'#ffc629':currentColor.toLowerCase()==='#ffc629'?'#171717':'#fff';c.font='700 43px Poppins,Arial';c.textAlign='center';if(currentPrint!=='minimal')c.fillText('MH INNOVATION',256,138);const texture=new T.CanvasTexture(text);texture.colorSpace=T.SRGBColorSpace;mark=new T.Mesh(new T.PlaneGeometry(w*.83,h*.48),new T.MeshBasicMaterial({map:texture,transparent:true,depthWrite:false}));mark.position.set(0,-.08,d/2+.008);root.add(mark);root.rotation.set(-.1,-.5,0);}
      rebuild();
      const resize=()=>{const w=Math.max(1,canvas.clientWidth),h=Math.max(1,canvas.clientHeight);renderer.setSize(w,h,false);camera.aspect=w/h;camera.lookAt(0,0,0);camera.updateProjectionMatrix()};new ResizeObserver(resize).observe(canvas);resize();
      let dragging=false,x=0,y=0;canvas.addEventListener('pointerdown',e=>{dragging=true;x=e.clientX;y=e.clientY;canvas.setPointerCapture(e.pointerId)});canvas.addEventListener('pointermove',e=>{if(!dragging)return;root.rotation.y+=(e.clientX-x)*.009;root.rotation.x+=(e.clientY-y)*.008;x=e.clientX;y=e.clientY});canvas.addEventListener('pointerup',()=>dragging=false);canvas.addEventListener('pointercancel',()=>dragging=false);
      function loop(){renderer.render(scene,camera);requestAnimationFrame(loop)}loop();
      model={refresh(){colorMat.color.set(currentColor);sideMat.color.set(currentColor).multiplyScalar(.72);const rough=currentFinish==='gloss'?.18:currentFinish==='natural'?.92:.62;colorMat.roughness=rough;sideMat.roughness=rough;rebuild()}};
    } catch (error) { console.warn('Using 2D packaging preview:',error); model=fallback(canvas); }
  }
  initThree();
  $$('.choice[data-style]').forEach(button=>button.addEventListener('click',()=>{$$('.choice[data-style]').forEach(item=>item.classList.toggle('active',item===button));currentStyle=button.dataset.style;updateSummary();model?.refresh()}));
  $$('.swatch').forEach(button=>button.addEventListener('click',()=>{$$('.swatch').forEach(item=>item.classList.toggle('active',item===button));currentColor=button.dataset.color;model?.refresh()}));
  $('#finish')?.addEventListener('change',event=>{currentFinish=event.target.value;updateSummary();model?.refresh()});
  $('#printStyle')?.addEventListener('change',event=>{currentPrint=event.target.value;model?.refresh()});
  $('#quoteForm')?.addEventListener('submit',event=>{event.preventDefault();const data=new FormData(event.currentTarget);const lines=[`Name: ${data.get('name')}`,`Email: ${data.get('email')}`,`Phone: ${data.get('phone')||'Not provided'}`,`Company: ${data.get('company')||'Not provided'}`,`Box style: ${data.get('style')}`,`Quantity: ${data.get('quantity')||'Not provided'}`,`Project details: ${data.get('details')||'Not provided'}`];const subject=encodeURIComponent(`Custom packaging project - ${data.get('company')||data.get('name')}`);const body=encodeURIComponent(lines.join('\n'));window.location.href=`mailto:sales@mhinnovation.com?subject=${subject}&body=${body}`;toast('Your email app is opening with the project details.');});
  $('#newsletterForm')?.addEventListener('submit',event=>{event.preventDefault();const email=$('#newsletterEmail').value;window.location.href=`mailto:sales@mhinnovation.com?subject=${encodeURIComponent('Packaging tips subscription')}&body=${encodeURIComponent(`Please add ${email} to packaging updates.`)}`;toast('Your email app is opening to request the subscription.');});
})();