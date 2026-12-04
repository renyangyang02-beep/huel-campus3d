/* 建筑题字招牌（郑东校区）
 *
 * 依据官方图库与本地实景照片，给 GLB 未烘焙题字的建筑补透明文字牌：
 * - 图书馆 g_library_cm56cead3d39：门廊额枋深墨行楷「图书馆」
 * - 第二食堂 gate_close.jpg：竖排白字「第二食堂」+ 正中绿底「知味轩餐厅」
 * - 第三食堂 canteen2.jpg：竖排白字「第三食堂」+ 楼顶红字「河南财经政法大学第三餐厅」
 * - 南门 south_gate.jpg：校名石「河南财经政法大学」
 *
 * 坐标取自 GLB 节点世界坐标（x 东、y 高、z=-( buildings.json 的 y )）。
 * 不参与建筑拾取（无 buildingId），不受季节遍历影响（材质名独立）。
 */
(function () {
  'use strict';

  // rotY: 0 表示法线朝 +z；Math.PI/2 表示法线朝 +x。
  const SIGNS = [
    // 图书馆：门廊 B_library_portico 南表面 z≈33.3，额枋高≈11.4
    { img: './sign_library.png', pos: [0, 11.4, 33.42], width: 15.0, height: 2.5, rotY: 0 },

    // 第二食堂 p17：body x[-162,-63] z[-396,-310] y[0,13]。
    // 竖排「第二食堂」贴西南角墙；绿底「知味轩餐厅」贴南立面中部。
    { img: './sign_canteen2_vertical.png', pos: [-150, 7.5, -309.3], width: 4.2, height: 12.5, rotY: 0 },
    { img: './sign_canteen2_board.png', pos: [-112, 9.5, -309.2], width: 16.0, height: 3.9, rotY: 0 },

    // 第三食堂 p19：body x[230,313] z[-476,-408] y[0,16]。
    // 竖排「第三食堂」贴东端墙，楼顶横幅贴女儿墙上沿。
    { img: './sign_canteen3_vertical.png', pos: [312.9, 8.0, -441], width: 4.2, height: 12.5, rotY: Math.PI / 2 },
    { img: './sign_canteen3_top.png', pos: [271, 17.4, -407.3], width: 30.0, height: 3.75, rotY: 0 },

    // 鼎新楼A座 pDX_A：财菁印象校园文创中心在 A 座一层，不是独立楼栋。
    // v40.4：A/B 已整体北移到第三餐厅西北侧、弘德路北侧；A 座南立面玻璃大厅
    // 南表面 z≈-542，招牌贴在玻璃大厅南面上方，避免被树和低角度遮挡。
    // v40.2：楼体已抬 2.4m 高台，招牌 y 同步 +2.4，否则会陷进台座里。
    { img: './sign_culture_center.png', pos: [145, 15.9, -540.5], width: 24.0, height: 5.2, rotY: 0 },

    // 南门 pGateS：v36 按用户要求把花坛+石碑整体往路前移——碑体世界 z≈428
    // (中心 428, 南表面 428.6)，题字贴南表面 z≈428.75、高 1.75；碑始终在花坛正中，
    // 门柱仍在中轴 z≈400，车道完全敞开。
    { img: './sign_gate_s.png', pos: [0, 1.75, 428.75], width: 15.0, height: 2.44, rotY: 0 }
  ];

  let installed = false;

  function install(THREE, exteriorRoot) {
    if (installed || !THREE || !exteriorRoot) return;
    installed = true;
    const loader = new THREE.TextureLoader();
    SIGNS.forEach(function (cfg) {
      loader.load(cfg.img, function (tex) {
        if (THREE.SRGBColorSpace) tex.colorSpace = THREE.SRGBColorSpace;
        tex.anisotropy = 8;
        const mat = new THREE.MeshBasicMaterial({
          map: tex, transparent: true, opacity: 0.97,
          depthWrite: false, side: THREE.DoubleSide, toneMapped: false
        });
        mat.name = 'sign_lettering';
        const plane = new THREE.Mesh(new THREE.PlaneGeometry(cfg.width, cfg.height), mat);
        plane.name = 'SIGN_' + cfg.img.replace(/[.\/]/g, '_');
        plane.position.set(cfg.pos[0], cfg.pos[1], cfg.pos[2]);
        plane.rotation.y = cfg.rotY || 0;
        plane.renderOrder = 3;
        exteriorRoot.add(plane);
      }, undefined, function (e) {
        console.warn('题字贴图加载失败', cfg.img, e);
      });
    });
  }

  window.CampusSigns = { install: install };
})();
