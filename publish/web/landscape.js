/* landscape.js — 立体景观层（v30）
 * 恢复早期版本被删掉的湖面/经世亭/垂柳/广场/中轴/路灯/花坛。
 * 纯 three.js 程序化生成，不改动 GLB 模型；加载外观模型后调用 install()。
 * 坐标以图书馆为原点（米），与 buildings.json 一致；three.js 中 z = -y。
 */
(function () {
  'use strict';
  let THREE = null; // install() 时赋值

  // 纹理图像素 -> 世界坐标
  // 与 index.html 的 w2p 严格互逆：地面纹理是规划图 1100x1220 的放大版，
  // 规划图中图书馆位于 (477,774)，1.09 m/px；图书馆世界原点 (0,0)，three z=-y。
  const IMG_W = 2446, IMG_H = 2712;
  const SX = IMG_W / 1100, SY = IMG_H / 1220; // 2.2236 / 2.2230
  const MPP = 1.09, LIB_PX = 477, LIB_PY = 774;
  function tex(tx, ty) {
    const x = (tx / SX - LIB_PX) * MPP;
    const z = (ty / SY - LIB_PY) * MPP; // three z = -(world y)，w2p 中 y = (774-planY)*MPP，故 z=(planY-774)*MPP
    return [x, z];
  }
  // 按图像像素多边形生成水面/铺装（返回 [x,z] 数组），y 为高度
  function poly(list) { return list.map(p => tex(p[0], p[1])); }

  const installed = new WeakSet();
  let group = null;
  let seasonMats = { water: [], willow: [], flower: [], grass: [] };
  let currentSeason = '夏';

  const P = {
    water: {
      // 明湖（图书馆东侧，网吧形弯曲）：依据卫星图深水区手工勾画
      ming: [[1300,1590],[1400,1560],[1490,1600],[1510,1690],[1470,1770],[1360,1780],[1300,1710],[1288,1640]],
      // 鉴湖（图书馆北侧细长水面）
      jian: [[960,1370],[1100,1350],[1170,1390],[1150,1460],[1030,1480],[950,1440]],
      // 图书馆东南侧小水面
      southeast: [[1500,1830],[1580,1810],[1620,1860],[1590,1910],[1520,1900]],
    },
    // 经世亭（湖中八角亭）——放明湖中心
    pavilion: [1398, 1672],
    // 广场铺装（图书馆南圆形广场）
    plaza: [1061, 1900],
    // 中轴步道：从广场向南到南门方向
    axis: [[1055,1930],[1067,1930],[1075,2420],[1047,2420]],
  };

  function mkMat(name, color, opts) {
    opts = opts || {};
    const m = new THREE.MeshStandardMaterial({
      color: new THREE.Color(color),
      roughness: opts.roughness != null ? opts.roughness : 0.85,
      metalness: opts.metalness != null ? opts.metalness : 0.0,
      transparent: !!opts.transparent,
      opacity: opts.opacity != null ? opts.opacity : 1,
      side: opts.side || THREE.FrontSide,
      flatShading: !!opts.flat,
    });
    m.name = name;
    return m;
  }

  function addMesh(parent, geo, mat, x, y, z, rotY) {
    const m = new THREE.Mesh(geo, mat);
    m.position.set(x, y, z);
    if (rotY) m.rotation.y = rotY;
    m.castShadow = true; m.receiveShadow = true;
    m.userData.landscape = true;
    parent.add(m);
    return m;
  }

  // 由 [x,z] 顶点生成水平面（ShapeGeometry 在 XZ 平面）
  function horizontalShape(points, y, mat, parent) {
    const shape = new THREE.Shape();
    shape.moveTo(points[0][0], points[0][1]);
    for (let i = 1; i < points.length; i++) shape.lineTo(points[i][0], points[i][1]);
    shape.closePath();
    const geo = new THREE.ShapeGeometry(shape);
    geo.rotateX(-Math.PI / 2); // XY -> XZ, 法线朝上
    return addMesh(parent, geo, mat, 0, y, 0);
  }

  function install(THREE_, exteriorRoot) {
    if (!THREE_ || !exteriorRoot) return;
    if (installed.has(exteriorRoot)) return;
    installed.add(exteriorRoot);
    THREE = THREE_;
    group = new THREE.Group();
    group.name = 'LANDSCAPE_v30';
    exteriorRoot.add(group);
    window.__lscGroup = group; // 调试用

    buildWater();
    buildPavilion();
    buildPlazaAndAxis();
    buildWillows();
    buildLamps();
    buildFlowerbeds();
    buildFlag();
    buildAvenueTrees();
    applySeason(currentSeason);
    // 让四季脚本切换时同步：注入一个可调用的钩子
    exposeSeasonHook();
  }

  function buildWater() {
    // v33: 地面已换回官方平面图（蓝色湖），立体水面统一为蓝色语义，
    // 与平面图湖色一致、强化"蓝=湖"的辨识；保留半透明反射层次。
    const waterMat = mkMat('lsc_water', '#4a96c9', { roughness: 0.28, metalness: 0.12, transparent: true, opacity: 0.78 });
    waterMat.envMapIntensity = 0.7;
    seasonMats.water.push(waterMat);
    // 岸线（浅色描边，呼应平面图湖岸）
    const bankMat = mkMat('lsc_bank', '#8fae7a', { roughness: 1 });
    Object.keys(P.water).forEach(k => {
      const pts = poly(P.water[k]);
      // 岸线：放大 1.06 倍
      const cx = pts.reduce((s,p)=>s+p[0],0)/pts.length, cz = pts.reduce((s,p)=>s+p[1],0)/pts.length;
      const bank = pts.map(p => [cx+(p[0]-cx)*1.06, cz+(p[1]-cz)*1.06]);
      horizontalShape(bank, 0.06, bankMat, group);
      horizontalShape(pts, 0.12, waterMat, group);
    });
  }

  function buildPavilion() {
    const [px, pz] = tex(P.pavilion[0], P.pavilion[1]);
    const pv = new THREE.Group(); pv.name = 'LANDSCAPE_pavilion';
    pv.position.set(px, 0, pz);
    const white = mkMat('lsc_pav_white', '#eef2f4', { roughness: 0.6 });
    const blue = mkMat('lsc_pav_blue', '#3f7faf', { roughness: 0.5 });
    const rail = mkMat('lsc_pav_rail', '#3a4a55', { roughness: 0.7 });
    const deck = mkMat('lsc_pav_deck', '#d8d2c4', { roughness: 0.9 });
    // 台基
    addMesh(pv, new THREE.CylinderGeometry(9, 9.5, 1.0, 8), deck, 0, 0.6, 0);
    // 8 根白柱
    for (let i = 0; i < 8; i++) {
      const a = i * Math.PI / 4;
      addMesh(pv, new THREE.CylinderGeometry(0.42, 0.42, 6.2, 8), white, 7.2*Math.cos(a), 4.1, 7.2*Math.sin(a));
    }
    // 栏杆（八角形一圈矮栏）
    for (let i = 0; i < 8; i++) {
      const a0 = i*Math.PI/4, a1=(i+1)*Math.PI/4;
      const x0=8.4*Math.cos(a0), z0=8.4*Math.sin(a0), x1=8.4*Math.cos(a1), z1=8.4*Math.sin(a1);
      const len=Math.hypot(x1-x0,z1-z0), ang=Math.atan2(z1-z0,x1-x0);
      addMesh(pv, new THREE.BoxGeometry(len, 1.1, 0.22), rail, (x0+x1)/2, 1.8, (z0+z1)/2, -ang);
    }
    // 顶盖：蓝色八角攒尖
    const roof = addMesh(pv, new THREE.ConeGeometry(11.5, 4.2, 8), blue, 0, 9.9, 0);
    roof.rotation.y = Math.PI/8;
    addMesh(pv, new THREE.CylinderGeometry(11.2, 11.2, 0.5, 8), white, 0, 7.6, 0).rotation.y = Math.PI/8;
    // 宝顶
    addMesh(pv, new THREE.SphereGeometry(0.8, 10, 8), blue, 0, 12.2, 0);
    group.add(pv);
  }

  function buildPlazaAndAxis() {
    const stone = mkMat('lsc_stone', '#cfd3cd', { roughness: 0.95 });
    const trim = mkMat('lsc_trim', '#aeb6b2', { roughness: 0.95 });
    // 图书馆前圆形广场（三层同心）
    const [cx, cz] = tex(P.plaza[0], P.plaza[1]);
    addMesh(group, new THREE.CylinderGeometry(46, 46, 0.35, 48), trim, cx, 0.18, cz);
    addMesh(group, new THREE.CylinderGeometry(40, 40, 0.4, 48), stone, cx, 0.36, cz);
    addMesh(group, new THREE.CylinderGeometry(16, 16, 0.45, 32), trim, cx, 0.55, cz);
    // 中轴步道
    const axisPts = poly(P.axis);
    horizontalShape(axisPts, 0.22, stone, group);
  }

  function buildWillows() {
    // 垂柳：沿湖岸成排，枝条下垂
    const crown = mkMat('lsc_willow', '#4f9a5a', { roughness: 0.95, flat: true });
    const trunk = mkMat('lsc_trunk', '#5b4630', { roughness: 1 });
    seasonMats.willow.push(crown);
    const spots = [];
    const ringAround = (pts, n, offset) => {
      const cx = pts.reduce((s,p)=>s+p[0],0)/pts.length, cz = pts.reduce((s,p)=>s+p[1],0)/pts.length;
      for (let i=0;i<n;i++){
        const ang = i/n*Math.PI*2;
        const r = 1 + (Math.random()*0.12-0.06);
        // 取一个近似椭圆半径
        const rx = Math.max(...pts.map(p=>Math.abs(p[0]-cx)))*offset*r;
        const rz = Math.max(...pts.map(p=>Math.abs(p[1]-cz)))*offset*r;
        spots.push([cx+Math.cos(ang)*rx, cz+Math.sin(ang)*rz]);
      }
    };
    ringAround(poly(P.water.ming), 16, 1.14);
    ringAround(poly(P.water.jian), 10, 1.16);
    // 中轴两侧行道树
    const [ax,az]=tex(P.plaza[0],P.plaza[1]);
    for(let i=0;i<9;i++){
      spots.push([ax-26, az+30+i*34]);
      spots.push([ax+26, az+30+i*34]);
    }
    spots.forEach(([x,z])=>{
      const g=new THREE.Group(); g.position.set(x,0,z);
      const h=6+Math.random()*3;
      addMesh(g, new THREE.CylinderGeometry(0.35,0.5,h,6), trunk, 0, h/2, 0);
      // 垂柳：中心球 + 下垂枝条
      const c=addMesh(g, new THREE.SphereGeometry(3.2,8,6), crown, 0, h+1.2, 0);
      c.scale.y=0.75;
      for(let k=0;k<6;k++){
        const a=k/6*Math.PI*2;
        const br=addMesh(g, new THREE.ConeGeometry(0.9, 4.5, 5), crown,
          2.0*Math.cos(a), h-0.3, 2.0*Math.sin(a));
        br.rotation.z = Math.cos(a)*0.25; br.rotation.x = -Math.sin(a)*0.25;
      }
      group.add(g);
    });
  }

  function buildLamps() {
    const pole = mkMat('lsc_lamp_pole', '#4a5055', { roughness: 0.6, metalness: 0.3 });
    const head = mkMat('lsc_lamp_head', '#fff4d0', { roughness: 0.3, emissive: 0x554422 });
    const [ax,az]=tex(P.plaza[0],P.plaza[1]);
    for(let i=0;i<10;i++){
      const z=az+40+i*40;
      for(const dx of [-20,20]){
        const g=new THREE.Group(); g.position.set(ax+dx,0,z);
        addMesh(g, new THREE.CylinderGeometry(0.18,0.24,7,8), pole, 0,3.5,0);
        addMesh(g, new THREE.BoxGeometry(1.6,0.35,0.6), head, 0,7.1,0);
        group.add(g);
      }
    }
  }

  function buildFlowerbeds() {
    const colors=['#d95b6a','#e8b34a','#c85fa8','#e07a4a','#f0d24a'];
    const mats=colors.map((c,i)=>{const m=mkMat('lsc_flower_'+i,c,{roughness:0.9,flat:true});seasonMats.flower.push(m);return m;});
    const leaf=mkMat('lsc_leaf','#4a8a42',{roughness:0.95});
    const [ax,az]=tex(P.plaza[0],P.plaza[1]);
    const beds=[[ax-40,az+10],[ax+40,az+10],[ax-40,az+150],[ax+40,az+150],[ax,az-70]];
    beds.forEach(([x,z])=>{
      addMesh(group,new THREE.CylinderGeometry(7,7,0.6,16),leaf,x,0.3,z);
      for(let i=0;i<14;i++){
        const a=Math.random()*Math.PI*2, r=Math.random()*5.5;
        const m=mats[Math.floor(Math.random()*mats.length)];
        addMesh(group,new THREE.SphereGeometry(0.7+Math.random()*0.4,6,5),m,
          x+Math.cos(a)*r,0.9,z+Math.sin(a)*r);
      }
    });
  }

  // 校园主干道行道树：让鸟瞰/街景都有整齐的绿化轴线，而不是零散几棵
  function buildAvenueTrees() {
    const crown = mkMat('lsc_avenue_crown', '#4b9152', { roughness: 0.95, flat: true });
    const trunk = mkMat('lsc_avenue_trunk', '#5b4630', { roughness: 1 });
    seasonMats.willow.push(crown); // 随季节变色
    const [ax, az] = tex(P.plaza[0], P.plaza[1]);
    const lines = [];
    // 中轴（图书馆前广场向南，已在 buildWillows 有一批，这里补更远段）
    // 东西横向主干道（规划图中 y≈300 与 y≈520 两条）
    [[-1, tex(300, 1180)], [1, tex(300, 1520)]].forEach(([s, pt]) => lines.push({ x0: pt[0], z0: pt[1], x1: ax, z1: pt[1], n: 14 }));
    // 图书馆东西两侧纵向道路
    lines.push({ x0: ax - 120, z0: az - 260, x1: ax - 120, z1: az + 320, n: 16 });
    lines.push({ x0: ax + 210, z0: az - 260, x1: ax + 210, z1: az + 320, n: 16 });
    lines.forEach(cfg => {
      for (let i = 0; i < cfg.n; i++) {
        const t = i / (cfg.n - 1);
        const x = cfg.x0 + (cfg.x1 - cfg.x0) * t;
        const z = cfg.z0 + (cfg.z1 - cfg.z0) * t;
        const g = new THREE.Group(); g.position.set(x, 0, z);
        const h = 5.5 + Math.random() * 2.5;
        addMesh(g, new THREE.CylinderGeometry(0.3, 0.45, h, 6), trunk, 0, h / 2, 0);
        addMesh(g, new THREE.SphereGeometry(2.8, 8, 6), crown, 0, h + 1, 0).scale.y = 0.8;
        group.add(g);
      }
    });
  }

  function buildFlag() {
    const [fx,fz]=tex(1061,1960);
    const base=mkMat('lsc_flag_base','#c9ccc6',{roughness:0.9});
    const pole=mkMat('lsc_flag_pole','#d8d8d8',{roughness:0.4,metalness:0.5});
    const flag=mkMat('lsc_flag','#d8332e',{roughness:0.8,side:THREE.DoubleSide});
    addMesh(group,new THREE.CylinderGeometry(3,3.4,1.2,16),base,fx,0.6,fz);
    addMesh(group,new THREE.CylinderGeometry(0.16,0.16,20,10),pole,fx,10,fz);
    addMesh(group,new THREE.PlaneGeometry(5,3.2),flag,fx+2.6,17,fz);
  }

  // 四季配色：只改材质颜色，不重建几何
  const SEASON = {
    '春': { water:'#5aa6d4', willow:'#7cc257', flower:['#ff9ec4','#ffd15c','#ff8fb1','#ffb07a','#fff07a'], stone:'#d6dad4' },
    '夏': { water:'#4a96c9', willow:'#4f9a5a', flower:['#d95b6a','#e8b34a','#c85fa8','#e07a4a','#f0d24a'], stone:'#cfd3cd' },
    '秋': { water:'#3f86b8', willow:'#c99a3e', flower:['#d2691e','#e0a92e','#b5651d','#d98c2b','#e6c34a'], stone:'#c9cbc4' },
    '冬': { water:'#7ba6c4', willow:'#6a7768', flower:['#b8c0c4','#c8ced2','#aeb8bd','#c4cace','#d0d5d8'], stone:'#c4c7c4' },
  };
  function applySeason(s) {
    currentSeason=s;
    const c=SEASON[s]||SEASON['夏'];
    seasonMats.water.forEach(m=>m.color.set(c.water));
    seasonMats.willow.forEach(m=>m.color.set(c.willow));
    seasonMats.flower.forEach((m,i)=>m.color.set(c.flower[i%c.flower.length]));
  }
  function exposeSeasonHook() {
    // 直接监听季节按钮点击（捕获阶段，确保与 season.js 都收到），并跟随其 apply
    if (window.__lscSeasonHooked) return;
    window.__lscSeasonHooked = true;
    document.addEventListener('click', function (e) {
      const b = e.target.closest && e.target.closest('[data-season-btn]');
      if (b) applySeason(b.getAttribute('data-season-btn'));
    }, true);
    // 若 CampusSeasons 已可用，初始化后同步一次当前季节
    try {
      const CS = window.CampusSeasons;
      if (CS && CS.get) applySeason(CS.get());
    } catch (err) { /* ignore */ }
  }

  window.CampusLandscape={ install:install, applySeason:applySeason, tex:tex };
})();
