/* Browser adapter; the parameter driver itself remains DOM-free. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.AfterlifeLive2DLoader = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  function create(box, opts) {
    const D = window.AfterlifeLive2D, motion = opts.motion || (opts.reduced ? 'rest' : 'full'), reduced = motion === 'rest', modelUrl = opts.model;
    const canvas = document.createElement('canvas'); canvas.setAttribute('aria-hidden', 'true'); canvas.style.cssText = 'position:absolute;inset:0;width:100%;height:100%;pointer-events:none';
    box.appendChild(canvas);
    const app = new PIXI.Application({ view: canvas, transparent: true, autoStart: false, resizeTo: box, antialias: true, resolution: Math.min(window.devicePixelRatio || 1, 2), autoDensity: true });
    let model = null, destroyed = false, gaze = { x: 0, y: 0 }, lip = null, visible = true, hidden = document.hidden, present = new Set();
    const expr = new D.ExpressionBlender({ reduced }), idle = new D.IdleScheduler({ motion }), mouthF = new D.MouthFilter(), overrides = {};
    const update = () => {
      if (!model || destroyed || hidden) return;
      const now = performance.now();
      const core = model.internalModel.coreModel;
      present = new Set(Object.keys(D.RANGES).filter((id) => core.getParameterIndex(id) >= 0));
      const m = D.mouthParams(lip, { params: present });
      const values = mouthF.update(D.compose({ idle: idle.update(now, gaze), expr: expr.at(now), mouth: m, override: overrides, params: present, talking: !!(lip && lip.active), mouthBlend: lip ? lip.patch : 0 }), now);
      Object.assign(values, D.compose({ override: overrides, params: present }));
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
      return { get model() { return model; }, setEmotion(n) { expr.set(n, performance.now()); }, setLipState(s) { lip = s; }, setGaze(x, y) { gaze = { x, y: y == null ? 0 : y }; }, setMotion(m) { idle.motion = D.MOTION[m] !== undefined ? m : 'full'; expr.reduced = idle.motion === 'rest'; expr.duration = expr.reduced ? 0 : 350; }, setReduced(v) { this.setMotion(v ? 'rest' : 'full'); }, get motion() { return idle.motion; }, setParam(id, value) { if (model && D.RANGES[id] && model.internalModel.coreModel.getParameterIndex(id) >= 0) overrides[id] = value; }, setParams(values) { for (const [id, value] of Object.entries(values || {})) this.setParam(id, value); }, clearParam(id) { delete overrides[id]; }, clearParams() { for (const id of Object.keys(overrides)) delete overrides[id]; }, getParam(id) { const core = model && model.internalModel.coreModel; return D.RANGES[id] && core && core.getParameterIndex(id) >= 0 ? core.getParameterValueById(id) : undefined; }, params() { const core = model.internalModel.coreModel; return Object.entries(D.RANGES).filter(([id]) => core.getParameterIndex(id) >= 0).map(([id, [min, max]]) => ({ id, min, max, default: id === 'ParamEyeLOpen' || id === 'ParamEyeROpen' ? 1 : 0, value: core.getParameterValueById(id) })); }, setVisible(v) { visible = !!v; visibility(); }, destroy() { destroyed = true; resize ? resize.disconnect() : removeEventListener('resize', fit); document.removeEventListener('visibilitychange', visibility); removeUpdate && removeUpdate(); app.destroy(true, { children: true, texture: false, baseTexture: false }); canvas.remove(); } };
    }).catch((e) => { destroyed = true; resize ? resize.disconnect() : removeEventListener('resize', fit); document.removeEventListener('visibilitychange', visibility); app.destroy(true, { children: true, texture: false, baseTexture: false }); canvas.remove(); throw e; });
  }
  return { create };
});
