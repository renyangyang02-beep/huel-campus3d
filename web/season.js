/* 四季植被与氛围切换（郑东校区）
 *
 * 依据 output/ref_library/reference_library.json 的实景标注：
 * 秋：金黄集中在银杏大道和湖岸，常绿骨架仍在，不做全园泛黄；
 * 冬：多数落叶树只剩灰绿枝干，不做整园纯白；
 * 春：新叶浅绿、花木明亮；夏：浓密深绿。
 *
 * 只改材质颜色 / 光照强度，不改几何，不重建 GLB。
 */
(function () {
  'use strict';

  const PRESETS = {
    '春': {
      crown: ['#4b8a3f', '#5f9d4b', '#76ae58'], trunk: '#4a3a2a',
      ground: '#f2f7e9', sky: '#e4f0fa', fog: '#e4f0fa',
      sun: '#fff6e6', sunIntensity: 2.30, hemiSky: '#ffffff', hemiGround: '#c4d2a8',
      fill: 0.45, exposure: null,
      note: '新叶浅绿，玉兰、樱花、郁金香与二月兰依次开放'
    },
    '夏': {
      crown: ['#1f5529', '#2e6a34', '#3d7e3e'], trunk: '#3b2d20',
      ground: '#f7faf2', sky: '#e9f1f8', fog: '#e9f1f8',
      sun: '#fff4e2', sunIntensity: 2.35, hemiSky: '#ffffff', hemiGround: '#b0bca4',
      fill: 0.45, exposure: null,
      note: '树冠浓密深绿，湖面荷叶，绿荫覆盖率高'
    },
    '秋': {
      // 深浅三档只让一部分树转金黄，保留常绿骨架，符合航拍全景的“绿中带金”
      crown: ['#4f6a32', '#8a8137', '#b49343'], trunk: '#463526',
      ground: '#f5eddc', sky: '#e8eee9', fog: '#e8eee9',
      sun: '#ffeed6', sunIntensity: 2.15, hemiSky: '#fffaf0', hemiGround: '#c9c2a5',
      fill: 0.42, exposure: null,
      note: '银杏大道与湖岸金黄，常绿树仍占多数'
    },
    '冬': {
      crown: ['#45564a', '#5b6a5a', '#74806c'], trunk: '#3d332b',
      ground: '#eaf0f2', sky: '#dfe8ef', fog: '#dfe8ef',
      sun: '#eaf1ff', sunIntensity: 1.95, hemiSky: '#f2f7ff', hemiGround: '#c2cad2',
      fill: 0.40, exposure: null,
      note: '落叶树只剩枝干，常绿骨架保留，雪为局部覆盖'
    }
  };

  const ORDER = ['春', '夏', '秋', '冬'];
  let current = '夏';
  let ctxRef = null;

  function apply(season, ctx) {
    const p = PRESETS[season] || PRESETS['夏'];
    current = PRESETS[season] ? season : '夏';
    ctxRef = ctx || ctxRef || {};

    if (ctxRef.exteriorRoot && ctxRef.exteriorRoot.traverse) {
      ctxRef.exteriorRoot.traverse(function (o) {
        if (!o.isMesh || !o.material) return;
        const mats = Array.isArray(o.material) ? o.material : [o.material];
        for (const m of mats) {
          if (!m || !m.color) continue;
          if (m.name === 'crown_dark') m.color.set(p.crown[0]);
          else if (m.name === 'crown_mid') m.color.set(p.crown[1]);
          else if (m.name === 'crown_light') m.color.set(p.crown[2]);
          else if (m.name === 'trunk_v22') m.color.set(p.trunk);
          else if (m.name === 'SITE_full_mat') m.color.set(p.ground);
        }
      });
    }

    const scene = ctxRef.scene;
    if (scene) {
      if (scene.background && scene.background.set) scene.background.set(p.sky);
      if (scene.fog && scene.fog.color && scene.fog.color.set) scene.fog.color.set(p.fog);
      const lights = (scene.children || []).filter(function (o) { return o.isLight; });
      const hemi = lights.find(function (o) { return o.isHemisphereLight; });
      const dirs = lights.filter(function (o) { return o.isDirectionalLight; });
      if (hemi) {
        if (hemi.color && hemi.color.set) hemi.color.set(p.hemiSky);
        if (hemi.groundColor && hemi.groundColor.set) hemi.groundColor.set(p.hemiGround);
      }
      if (dirs[0]) {
        if (dirs[0].color && dirs[0].color.set) dirs[0].color.set(p.sun);
        dirs[0].intensity = p.sunIntensity;
      }
      if (dirs[1]) dirs[1].intensity = p.fill;
    }
    if (ctxRef.renderer && p.exposure !== null) ctxRef.renderer.toneMappingExposure = p.exposure;

    try { localStorage.setItem('huel-season', current); } catch (e) { /* 隐私模式忽略 */ }
    document.documentElement.setAttribute('data-season', current);
    document.querySelectorAll('[data-season-btn]').forEach(function (b) {
      const on = b.getAttribute('data-season-btn') === current;
      b.classList.toggle('on', on);
      b.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    const tip = document.getElementById('seasonTip');
    if (tip) tip.textContent = p.note;
    return current;
  }

  function init(ctx) {
    ctxRef = ctx || {};
    // 独立浮层，避免被左侧楼宇列表或底部工具栏遮挡
    const bar = document.body;
    if (bar && !document.getElementById('seasonSwitch')) {
      const wrap = document.createElement('span');
      wrap.id = 'seasonSwitch';
      wrap.className = 'season-switch panel';
      wrap.innerHTML = '<span class="season-label">季节</span>' +
        ORDER.map(function (s) {
          return '<button type="button" data-season-btn="' + s + '" title="' + PRESETS[s].note + '">' + s + '</button>';
        }).join('') +
        '<span id="seasonTip" class="season-tip"></span>';
      bar.appendChild(wrap);
      wrap.addEventListener('click', function (e) {
        const b = e.target.closest('[data-season-btn]');
        if (b) apply(b.getAttribute('data-season-btn'), ctxRef);
      });
    }
    let saved = '夏';
    try { saved = localStorage.getItem('huel-season') || '夏'; } catch (e) { /* ignore */ }
    apply(saved, ctx);
  }

  window.CampusSeasons = {
    PRESETS: PRESETS,
    apply: apply,
    init: init,
    get: function () { return current; }
  };
})();
