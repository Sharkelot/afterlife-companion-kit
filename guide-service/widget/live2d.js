/* Browser adapter; the parameter driver itself remains DOM-free. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.AfterlifeLive2DLoader = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  function create(box, opts) {
    const has = (core, id) => { const i = core.getParameterIndex(id); return i >= 0 && i < core.getParameterCount(); };   // the framework registers unknown ids past the count instead of returning -1
    const D = window.AfterlifeLive2D, motion = opts.motion || (opts.reduced ? 'rest' : 'full'), reduced = motion === 'rest', modelUrl = opts.model;
    const canvas = document.createElement('canvas'); canvas.setAttribute('aria-hidden', 'true'); canvas.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;pointer-events:none';
    box.appendChild(canvas);
    const app = new PIXI.Application({ view: canvas, transparent: true, autoStart: false, resizeTo: box, antialias: true, resolution: Math.min(window.devicePixelRatio || 1, 2), autoDensity: true });
    let model = null, destroyed = false, gaze = { x: 0, y: 0 }, lip = null, visible = true, hidden = document.hidden, present = new Set();
    const expr = new D.ExpressionBlender({ reduced }), idle = new D.IdleScheduler({ motion }), mouthF = new D.MouthFilter(), overrides = {}, resets = {};
    let blend = 0, lastNow = null;   // talk <-> idle hand-over, ramped here so a feed that steps patch 0 -> 1 (the hub) still cross-fades
    const update = () => {
      if (!model || destroyed || hidden) return;
      const now = performance.now();
      const core = model.internalModel.coreModel;
      present = new Set(Object.keys(D.RANGES).filter((id) => has(core, id)));
      const m = D.mouthParams(lip, { params: present }), want = lip && lip.active ? Math.min(1, Math.max(0, lip.patch === undefined ? 1 : lip.patch)) : 0;
      blend += (want - blend) * (1 - Math.exp(-Math.min(100, lastNow === null ? 16 : now - lastNow) / 25)); lastNow = now; if (Math.abs(want - blend) < .002) blend = want;
      const values = mouthF.update(D.compose({ idle: idle.update(now, gaze), expr: expr.at(now), mouth: m, override: overrides, params: present, talking: blend > 0, mouthBlend: blend }), now);
      Object.assign(values, D.compose({ override: overrides, params: present }));
      // a cleared override gets the model default once: the runtime keeps a parameter's last saved value when nothing writes it
      for (const id of Object.keys(resets)) { if (!(id in values)) values[id] = core.getParameterDefaultValue(core.getParameterIndex(id)); delete resets[id]; }
      for (const [id, value] of Object.entries(values)) model.internalModel.coreModel.setParameterValueById(id, value);
    };
    let removeUpdate;
    let modelWidth = 0, modelHeight = 0;
    const fit = () => { if (!model || !box.clientWidth || !box.clientHeight) return; app.renderer.resize(box.clientWidth, box.clientHeight); model.scale.set(Math.min(box.clientWidth / modelWidth, box.clientHeight / modelHeight)); model.x = box.clientWidth / 2; model.y = box.clientHeight; };
    const visibility = () => { hidden = document.hidden || !visible; if (!hidden) fit(); if (hidden) app.ticker.stop(); else app.ticker.start(); };
    const resize = window.ResizeObserver ? new ResizeObserver(fit) : null; if (resize) resize.observe(box); else addEventListener('resize', fit);
    document.addEventListener('visibilitychange', visibility);
    return PIXI.live2d.Live2DModel.from(modelUrl, { autoInteract: false }).then((m) => {
      if (destroyed) { m.destroy(); return null; }
      model = m; app.stage.addChild(m); m.anchor.set(.5, 1); modelWidth = m.width; modelHeight = m.height; fit();
      const im = m.internalModel;
      im.eyeBlink = null; im.breath = null; im.motionManager.update = () => false; im.motionManager.expressionManager = null;
      removeUpdate = () => im.off && im.off('afterMotionUpdate', update);
      im.on('afterMotionUpdate', update);  // before saveParameters + physics, so hair/skirt physics reacts to the driven head/body
      app.ticker.start(); visibility();
      return { get model() { return model; }, setEmotion(n) { expr.set(n, performance.now()); }, setLipState(s) { lip = s; }, setGaze(x, y) { gaze = { x, y: y == null ? 0 : y }; }, setMotion(m) { idle.motion = D.MOTION[m] !== undefined ? m : 'full'; expr.reduced = idle.motion === 'rest'; }, setReduced(v) { this.setMotion(v ? 'rest' : 'full'); }, get motion() { return idle.motion; }, setParam(id, value) { if (model && D.RANGES[id] && has(model.internalModel.coreModel, id)) overrides[id] = value; }, setParams(values) { for (const [id, value] of Object.entries(values || {})) this.setParam(id, value); }, clearParam(id) { if (id in overrides) { delete overrides[id]; resets[id] = true; } }, clearParams() { for (const id of Object.keys(overrides)) this.clearParam(id); }, getParam(id) { const core = model && model.internalModel.coreModel; return D.RANGES[id] && core && has(core, id) ? core.getParameterValueById(id) : undefined; }, params() { const core = model.internalModel.coreModel; return Object.entries(D.RANGES).filter(([id]) => has(core, id)).map(([id, [min, max]]) => ({ id, min, max, default: core.getParameterDefaultValue(core.getParameterIndex(id)), value: core.getParameterValueById(id) })); }, setVisible(v) { visible = !!v; visibility(); }, destroy() { destroyed = true; resize ? resize.disconnect() : removeEventListener('resize', fit); document.removeEventListener('visibilitychange', visibility); removeUpdate && removeUpdate(); app.destroy(true, { children: true, texture: false, baseTexture: false }); canvas.remove(); } };
    }).catch((e) => { destroyed = true; resize ? resize.disconnect() : removeEventListener('resize', fit); document.removeEventListener('visibilitychange', visibility); app.destroy(true, { children: true, texture: false, baseTexture: false }); canvas.remove(); throw e; });
  }
  return { create };
});
