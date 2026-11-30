/* v32 材质增强层：在 three.js 层提升近景真实感，不改 GLB。
 * 1) 玻璃/金属材质：提高环境反射与层次，减少"塑料片"感。
 * 2) 建筑接地阴影（fake AO）：沿每栋楼底部铺一圈渐变暗色贴片，
 *    让建筑"落地"而不是浮在地面上，低角度近景尤其明显。
 * 3) 建筑立面底部渐变暗带：模拟墙脚积灰/遮蔽，增加立体层次。
 * 与 season.js / landscape.js 一样用 IIFE + window.CampusMaterialBoost 暴露。
 */
(function(){
'use strict';
let THREE = null;
let group = null;
const isSeason = { cur: '夏' };

// 生成一张径向渐变的"接地阴影"贴图：中间暗、边缘透明
function shadowTexture(){
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const x = c.getContext('2d');
  const g = x.createRadialGradient(64,64,8, 64,64,64);
  g.addColorStop(0.00,'rgba(20,32,28,0.46)');
  g.addColorStop(0.45,'rgba(20,32,28,0.30)');
  g.addColorStop(0.78,'rgba(20,32,28,0.10)');
  g.addColorStop(1.00,'rgba(20,32,28,0.00)');
  x.fillStyle = g; x.fillRect(0,0,128,128);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

// 按材质名增强：玻璃/金属/白墙。
function boostMaterials(root){
  const seen = new Set();
  root.traverse(o=>{
    if(!o.isMesh || !o.material) return;
    const mats = Array.isArray(o.material)?o.material:[o.material];
    for(const m of mats){
      if(seen.has(m.uuid)) continue; seen.add(m.uuid);
      const n = (m.name||'').toLowerCase();
      const isGlass = /glass|玻璃/.test(n) || (m.metalness>0.25 && m.roughness<0.35);
      const isStone = /stone|trim|white|fac_|gate/.test(n);
      if(isGlass){
        if('envMapIntensity' in m) m.envMapIntensity = 1.25;
        if('roughness' in m) m.roughness = Math.min(m.roughness, 0.16);
        if('metalness' in m) m.metalness = Math.max(m.metalness, 0.42);
      }else if(isStone){
        if('envMapIntensity' in m) m.envMapIntensity = 0.78;
        if('roughness' in m) m.roughness = Math.max(m.roughness, 0.62);
      }
      m.needsUpdate = true;
    }
  });
}

// 接地阴影：给每栋楼的 body 在地面上放一个略大的半透明渐变贴片。
function addGroundingShadows(root, tex){
  const bodies = [];
  root.traverse(o=>{
    if(o.isMesh && /^B_/.test(o.name) && /_body(?:_|$)/.test(o.name)) bodies.push(o);
  });
  let made = 0;
  const mat = new THREE.MeshBasicMaterial({
    map: tex, transparent: true, depthWrite: false, opacity: 0.9,
    polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
  });
  for(const b of bodies){
    const box = new THREE.Box3().setFromObject(b);
    if(box.isEmpty()) continue;
    const sx = box.max.x - box.min.x, sz = box.max.z - box.min.z;
    if(sx < 6 || sz < 6) continue;
    const geo = new THREE.PlaneGeometry(sx*1.42, sz*1.42);
    const m = new THREE.Mesh(geo, mat);
    m.rotation.x = -Math.PI/2;
    m.position.set((box.min.x+box.max.x)/2, 0.06, (box.min.z+box.max.z)/2);
    m.renderOrder = 2;
    m.name = 'AO_ground_' + b.name;
    group.add(m);
    made++;
  }
  return made;
}

function makeShadowTexture(){
  const c = document.createElement('canvas'); c.width = 8; c.height = 128;
  const x = c.getContext('2d');
  const g = x.createLinearGradient(0,0,0,128);
  g.addColorStop(0.00,'rgba(18,26,24,0.34)');
  g.addColorStop(0.30,'rgba(18,26,24,0.10)');
  g.addColorStop(1.00,'rgba(18,26,24,0.00)');
  x.fillStyle = g; x.fillRect(0,0,8,128);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

// 墙脚暗带：沿每栋 body 四面底部贴一圈竖向渐变，模拟环境遮蔽。
function addWallAO(root, tex){
  const bodies = [];
  root.traverse(o=>{
    if(o.isMesh && /^B_/.test(o.name) && /_body(?:_|$)/.test(o.name)) bodies.push(o);
  });
  const mat = new THREE.MeshBasicMaterial({
    map: tex, transparent: true, depthWrite: false, opacity: 0.85,
    side: THREE.DoubleSide, polygonOffset:true, polygonOffsetFactor:-1, polygonOffsetUnits:-1,
  });
  let made = 0;
  const H = 5.0; // 暗带高度 5m
  for(const b of bodies){
    const box = new THREE.Box3().setFromObject(b);
    if(box.isEmpty()) continue;
    const cx=(box.min.x+box.max.x)/2, cz=(box.min.z+box.max.z)/2;
    const sx=box.max.x-box.min.x, sz=box.max.z-box.min.z;
    if(sx<6||sz<6) continue;
    // 四个立面
    const specs=[
      [cx, box.min.z-0.05, sx, 0],
      [cx, box.max.z+0.05, sx, 0],
      [box.min.x-0.05, cz, sz, Math.PI/2],
      [box.max.x+0.05, cz, sz, Math.PI/2],
    ];
    for(const [px,pz,w,rot] of specs){
      const g = new THREE.PlaneGeometry(w, H);
      const m = new THREE.Mesh(g, mat);
      m.rotation.y = rot;
      m.position.set(px, H/2+0.05, pz);
      m.renderOrder = 3;
      m.name = 'AO_wall_' + b.name;
      group.add(m); made++;
    }
  }
  return made;
}

// 渐变天空：街景抬头不再是一片纯白，营造晴日校园氛围。
function makeSky(root){
  try{
    const c = document.createElement('canvas'); c.width=512; c.height=256;
    const x = c.getContext('2d');
    const g = x.createLinearGradient(0,0,0,256);
    g.addColorStop(0.00,'#7fb2e8');   // 天顶蓝
    g.addColorStop(0.42,'#b9d6f0');
    g.addColorStop(0.72,'#e8f1f8');   // 地平线暖白
    g.addColorStop(1.00,'#f2f0e6');
    x.fillStyle=g; x.fillRect(0,0,512,256);
    const t = new THREE.CanvasTexture(c);
    t.mapping = THREE.EquirectangularReflectionMapping;
    t.colorSpace = THREE.SRGBColorSpace;
    // 作为场景背景（不随相机移动的渐变球），天空方向由纹理 v 坐标决定。
    return t;
  }catch(e){ return null; }
}

function install(THREERef, exteriorRoot, scene){
  THREE = THREERef;
  if(!THREE || !exteriorRoot) return;
  group = new THREE.Group();
  group.name = 'MATERIAL_BOOST_v32';
  exteriorRoot.add(group);
  boostMaterials(exteriorRoot);
  const g1 = addGroundingShadows(exteriorRoot, shadowTexture());
  const g2 = addWallAO(exteriorRoot, makeShadowTexture());
  if(scene){
    const sky = makeSky(exteriorRoot);
    if(sky){ scene.background = sky; }
  }
  console.log('material_boost: glass/stone enhanced, AO patches', g1, g2, 'sky', !!scene);
}

window.CampusMaterialBoost = { install };
})();
