(() => {
  "use strict";
  if (window.__orbitCabin) return;
  const live = typeof hostStyle !== "undefined";
  const lifetime = new AbortController();
  const { signal } = lifetime;
  const $on = (target, event, listener, capture = false) =>
    target.addEventListener(event, listener, { signal, capture });
  const root = document.documentElement;
  const palette = {
    Luna: { name: "Luna", code: "M / 01", caption: "月球低轨", ink: "#a8ddff" },
    Terra: { name: "Terra", code: "E / 02", caption: "地球轨道", ink: "#85edff" },
    Sol: { name: "Sol", code: "S / 03", caption: "恒星近轨", ink: "#ffcf96" },
    Astra: { name: "Astra", code: "G / 04", caption: "深空星门", ink: "#d4bdff" },
  };
  const names = Object.keys(palette);
  const readPrefs = () => {
    try {
      return JSON.parse(localStorage.getItem("orbit.cabin.v1")) || {};
    } catch {
      return {};
    }
  };
  const saved = readPrefs();
  const prefs = {
    mode: names.includes(saved.mode) ? saved.mode : "auto",
    last: names.includes(saved.last) ? saved.last : "Terra",
    opacity: Math.max(42, Math.min(92, Number(saved.opacity) || 67)),
    blur: Number.isFinite(saved.blur) ? Math.max(0, Math.min(24, saved.blur)) : 8,
    pause: saved.pause ?? matchMedia("(prefers-reduced-motion:reduce)").matches,
    hudPause: saved.hudPause === true,
    dim: Number.isFinite(saved.dim) ? Math.max(0, Math.min(85, saved.dim)) : 12,
    enabled: saved.enabled !== false,
    intro: saved.intro !== false,
    leftAlign: saved.leftAlign === true,
  };
  function save() {
    try {
      localStorage.setItem("orbit.cabin.v1", JSON.stringify(prefs));
    } catch {}
  }
  const host = document.createElement("style");
  if (live) {
    host.textContent = hostStyle;
    document.head.append(host);
  }
  const base = document.createElement("div");
  base.id = "orbit-projection";
  Object.assign(base.style, {
    position: "fixed",
    inset: "0",
    zIndex: live ? "-2" : "0",
    overflow: "hidden",
    pointerEvents: "none",
    background: "#070d1b",
  });
  base.style.isolation = "isolate";
  const canvas = document.createElement("canvas");
  canvas.width = 1920;
  canvas.height = 1080;
  canvas.id = "orbit-glass";
  canvas.hidden = true;
  canvas.style.cssText = "position:absolute;pointer-events:none;mix-blend-mode:screen;z-index:2";
  base.append(canvas);
  document.body.prepend(base);
  const ui = document.createElement("div");
  ui.id = "orbit-instruments";
  // Never place a no-drag region over the native title bar.
  ui.style.display = "contents";
  document.body.append(ui);
  const shadow = ui.attachShadow({ mode: "open" });
  const style = document.createElement(live ? "style" : "link");
  if (live) style.textContent = panelStyle;
  else {
    style.rel = "stylesheet";
    style.href = "panel.css";
  }
  const svg = (paths) => '<svg viewBox="0 0 24 24" aria-hidden="true">' + paths + "</svg>";
  const icons = {
    logo: svg(
      '<circle cx="12" cy="12" r="7.5"/><ellipse cx="12" cy="12" rx="11.8" ry="3.4" transform="rotate(-36 12 12)"/><circle cx="18.8" cy="4.7" r="1.25" fill="currentColor"/>',
    ),
    close: svg('<path d="m6 6 12 12M6 18 18 6"/>'),
    check: svg('<path d="m5 12 4 4 10-10"/>'),
    play: svg('<path d="m8 5 11 7-11 7Z" fill="currentColor"/>'),
    pause: svg('<path d="M8 5v14m8-14v14" stroke-width="3"/>'),
    wallpaper: svg(
      '<rect x="3" y="4" width="18" height="16" rx="3"/><path d="m4 17 6-6 5 5 2-2 4 4"/><circle cx="16" cy="9" r="1"/>',
    ),
    pulse: svg(
      '<circle cx="12" cy="12" r="8"/><circle cx="12" cy="12" r="4"/><path d="M12 1v5m0 12v5M1 12h5m12 0h5"/>',
    ),
  };
  const shell = document.createElement("section");
  shell.id = "shell";
  shell.innerHTML = `
<button id="align" aria-label="会话左移" aria-pressed="false" hidden>${svg('<path d="M4 4v16M20 12H9m5-5-5 5 5 5"/>')}</button>
<button id="restore" title="观景舱设置 · Alt+Shift+O" aria-label="观景舱设置" aria-expanded="false" aria-controls="preferences">${icons.logo}</button>
<aside id="preferences" hidden aria-label="观景舱设置">
  <header>${icons.logo}<strong>观景舱</strong><small id="scene"></small>
    <button id="dismiss" aria-label="关闭设置">${icons.close}</button>
  </header>
  <div class="scenes">${names.map((n) => '<button data-scene="' + n + '" style="--planet:' + palette[n].ink + '" title="' + palette[n].caption + '"><i></i>' + n + "</button>").join("")}</div>
  <button id="follow" data-scene="auto" role="switch"><span>跟随模型</span><small id="matching"></small><i></i></button>
  <div class="controls">
    <button id="pause">${icons.wallpaper}壁纸<span></span></button>
    <button id="motion">${icons.pulse}HUD<span></span></button>
  </div>
  <label>背景暗化 <output></output><input type="range" min="0" max="85" id="dim"></label>
  <label>会话底色 <output></output><input type="range" min="42" max="92" id="opacity"></label>
  <label>会话磨砂 <output></output><input type="range" min="0" max="24" id="blur"></label>
  <button id="quota" hidden></button>
  <dl id="usage" hidden>
    <dt title="仅按可见回复连续增长时的字符量估算，不计工具等待">实时输出速度 ≈</dt><dd id="tps"></dd>
    <dt>会话输入缓存命中率</dt><dd id="hit"></dd>
    <dt>命中 / 未命中 tokens</dt><dd id="split"></dd>
  </dl>
  <details id="fileList" hidden><summary>任务文件</summary><div></div></details>
  <p id="info" role="status"></p>
  <div class="controls">
    <button id="intro" role="switch">启动开屏<span></span></button>
    <button id="replay">${icons.play}重播开屏</button>
  </div>
  <button id="disable">还原客户端外观</button>
</aside>`;
  shadow.append(style, shell);
  const $ = (sel) => shadow.querySelector(sel);
  const list = (sel) => [...shadow.querySelectorAll(sel)];
  const set = (sel, text) => {
    if ($(sel).textContent !== text) $(sel).textContent = text;
  };
  for (const b of list("button")) {
    b.type = "button";
    if (b.ariaLabel) b.title = b.ariaLabel;
  }
  const empty = {
    task: ["idle", ""],
    files: [],
    quota: [],
    scene: "",
    effort: "",
    persistent: false,
    fast: false,
  };
  let data = empty,
    scene = "",
    currentVideo,
    loadingVideo,
    logs = [],
    quotaIndex = 0,
    errorMessage = "";
  const urls = new Map(),
    transfers = new Map();
  // A paused film still has a definite depth frame. HUD motion has its
  // own clock; neither media time nor changes in task state drive it.
  const drawArt = instrumentArt();
  let projector,
    depth,
    lastPaintedFrame = -1,
    requestedFrame = 0;
  let clock = 0,
    ignition = -10,
    dirty = true;
  let lastPaint = 0,
    lastTick = 0,
    raf;
  function projectionError() {
    canvas.hidden = true;
    errorMessage = "全息投影未能加载，请检查 WebGL 2 和深度文件。";
    render();
  }
  try {
    projector = createProjector(canvas);
  } catch {
    projectionError();
  }
  $on(canvas, "webglcontextlost", (event) => {
    event.preventDefault();
    projector = null;
    projectionError();
  });
  $on(canvas, "webglcontextrestored", () => {
    projector = createProjector(canvas);
    dirty = true;
    errorMessage = "";
    render();
  });

  function trackFrame(video) {
    if (!video.requestVideoFrameCallback) return;
    video.requestVideoFrameCallback((_now, metadata) => {
      if (video !== currentVideo || signal.aborted) return;
      requestedFrame = Math.round(metadata.mediaTime * 30) % 450;
      trackFrame(video);
    });
  }
  function animate(now) {
    raf = requestAnimationFrame(animate);
    const dt = Math.min((now - lastTick) / 1000, 0.08);
    lastTick = now;
    if (!prefs.enabled || (document.hidden && !dirty)) return;
    if (!prefs.hudPause) clock += dt;
    if (!depth || !projector || currentVideo?.dataset.scene !== scene) return;
    const frame = currentVideo.requestVideoFrameCallback
      ? requestedFrame
      : Math.floor(currentVideo.currentTime * 30) % 450;
    const repaint = dirty || (!prefs.hudPause && now - lastPaint >= 30);
    if (!repaint && frame === lastPaintedFrame) return;
    const quota = data.quota[quotaIndex % Math.max(1, data.quota.length)];
    const art = repaint
      ? drawArt(clock, data, logs, palette[scene], quota, clock - ignition, prefs.hudPause)
      : null;
    projector.draw(planes[scene], depth, frame, art);
    if (repaint) lastPaint = now;
    dirty = false;
    lastPaintedFrame = frame;
    canvas.hidden = false;
  }

  function mountVideo(name) {
    if (!prefs.enabled) return;
    if (live && !urls.has(name + ".mp4")) {
      const img = urls.get(name + ".jpg");
      if (img && !currentVideo) base.style.backgroundImage = 'url("' + img + '")';
      return;
    }
    const video = document.createElement("video");
    video.dataset.scene = name;
    video.muted = true;
    video.loop = true;
    video.playsInline = true;
    video.preload = "auto";
    video.poster = live ? urls.get(name + ".jpg") : "media/" + name + ".jpg";
    video.src = live ? urls.get(name + ".mp4") : "media/" + name + ".mp4";
    Object.assign(video.style, {
      position: "absolute",
      opacity: 0,
      transition: "opacity .5s",
    });
    if (loadingVideo) {
      loadingVideo.pause();
      loadingVideo.remove();
    }
    loadingVideo = video;
    base.append(video);
    layout();
    let applied = false;
    function display() {
      if (applied || video !== loadingVideo) return;
      applied = true;
      const previous = currentVideo;
      currentVideo = video;
      requestedFrame = 0;
      lastPaintedFrame = -1;
      dirty = true;
      trackFrame(video);
      loadingVideo = null;
      video.style.opacity = "1";
      base.style.backgroundImage = "none";
      if (previous)
        setTimeout(() => {
          previous.pause();
          previous.remove();
        }, 520);
      playback();
    }
    video.onloadeddata = display;
    video.onerror = () => {
      errorMessage = "视频不可用 · 显示静帧";
      display();
      render();
    };
  }
  function playback() {
    const paused = prefs.pause || document.hidden || !prefs.enabled;
    if (currentVideo) {
      if (paused) currentVideo.pause();
      else if (!currentVideo.error)
        currentVideo.play().catch(() => {
          if (currentVideo?.paused && !document.hidden) {
            errorMessage = "播放受限 · 点击继续";
            render();
          }
        });
    }
    for (const [id, label, stopped] of [
      ["pause", "壁纸", prefs.pause],
      ["motion", "HUD 动效", prefs.hudPause],
    ]) {
      const button = $("#" + id);
      button.querySelector("span").innerHTML = stopped ? icons.play : icons.pause;
      button.title = button.ariaLabel = (stopped ? "播放" : "暂停") + label;
      button.setAttribute("aria-pressed", String(!stopped));
    }
  }
  function choose() {
    const next = prefs.mode === "auto" ? data.scene || prefs.last : prefs.mode;
    if (next !== scene) {
      transfers.clear();
      if (loadingVideo) {
        loadingVideo.pause();
        loadingVideo.remove();
        loadingVideo = null;
      }
      // Keep the last frame in place while the next scene is transferring.
      currentVideo?.pause();
      scene = next;
      prefs.last = scene;
      save();
      shell.style.setProperty("--ink", palette[scene].ink);
      root.style.setProperty("--orbit-tint", palette[scene].ink);
      canvas.hidden = true;
      depth = null;
      unpackDepth(planes[next].mask)
        .then((decoded) => {
          if (scene !== next || signal.aborted) return;
          depth = decoded;
          dirty = true;
        })
        .catch(projectionError);
      if (projector) errorMessage = "";
      mountVideo(scene);
    }
    set("#scene", scene);
    for (const b of list(".scenes button")) {
      b.setAttribute("aria-pressed", String(b.dataset.scene === prefs.mode));
      b.classList.toggle("current", b.dataset.scene === scene);
    }
    $("#follow").setAttribute("aria-checked", String(prefs.mode === "auto"));
    $("#follow").hidden = !live;
    set("#matching", data.scene || "未匹配时保留当前背景");
    layout();
  }
  function layout() {
    const width = innerWidth;
    const menu = live && document.querySelector("#root [data-app-shell-frame] [role=menubar]");
    const menuHeight = menu ? Math.max(0, menu.parentElement.getBoundingClientRect().bottom) : 0;
    const height = innerHeight - menuHeight;
    base.style.top = menuHeight + "px";
    const side = document.querySelector("#root [data-app-shell-workspace-row] > aside");
    // Swipe navigation retains hidden pages. Measure the active pane itself.
    const page = document.querySelector('[data-app-shell-active-page="true"]') || document;
    const pane = page.querySelector("[data-app-shell-main-pane]");
    const column = page.querySelector("[data-thread-scroll-footer] [data-thread-composer-backdrop]");
    if (pane !== watchedPane || column !== watchedColumn) {
      if (watchedPane) observer.unobserve(watchedPane);
      if (watchedColumn) observer.unobserve(watchedColumn);
      if (pane) observer.observe(pane);
      if (column) observer.observe(column);
      watchedPane = pane;
      watchedColumn = column;
    }
    const bounds = pane?.getBoundingClientRect();
    const sidebar = bounds?.width ? bounds.left : side?.getBoundingClientRect().width || 0;
    const rightPanel = bounds?.width ? Math.max(0, width - bounds.right) : 0;
    const available = Math.max(1, width - sidebar - rightPanel);
    const columnWidth = Math.min(available, column?.getBoundingClientRect().width || 768);
    const gutter = (available - columnWidth) / 2;
    const show = live && prefs.enabled;
    root.toggleAttribute("data-orbit", show);
    root.toggleAttribute("data-orbit-compact", show && gutter < 370);
    root.style.setProperty("--orbit-opacity", prefs.opacity + "%");
    root.style.setProperty("--orbit-blur", prefs.blur + "px");
    root.style.setProperty("--orbit-reading-width", columnWidth + "px");
    const offset = Math.max(0, Math.round(gutter * 0.72));
    root.style.setProperty("--orbit-shift", (prefs.leftAlign ? -offset : 0) + "px");
    const align = $("#align");
    align.hidden = !live;
    align.setAttribute("aria-pressed", String(prefs.leftAlign));
    align.title = prefs.leftAlign ? "恢复会话居中" : "会话左移";
    base.hidden = shell.hidden = !prefs.enabled;
    shell.style.right = (available > 390 ? rightPanel + 16 : 12) + "px";
    shell.style.top = (live ? menuHeight + 59 : 24) + "px";

    const frameWidth = Math.max(width - sidebar, (height * 16) / 9);
    const frameHeight = (frameWidth * 9) / 16;
    const [starX] = planes[scene].beacon;
    const focus =
      width - rightPanel - (gutter >= 370 ? gutter * 0.65 : Math.min(available * 0.36, height * 0.35));
    const target = live ? focus - starX * frameWidth : width * 0.55 - starX * frameWidth;
    const ox = Math.max(
      width - rightPanel - frameWidth,
      Math.min(live ? sidebar + available * 0.22 : 0, target),
    );
    const oy = (height - frameHeight) * 0.42;
    const extend = ox > sidebar + 2;
    const brightness = 1 - prefs.dim / 100;
    const poster = urls.get(scene + ".jpg");
    base.style.setProperty("--orbit-wall", extend && poster ? 'url("' + poster + '")' : "none");
    base.style.filter = "brightness(" + brightness + ")";
    base.style.backgroundRepeat = "no-repeat";
    base.style.backgroundSize = frameWidth + "px " + frameHeight + "px";
    base.style.backgroundPosition = ox + "px " + oy + "px";
    for (const layer of base.querySelectorAll("video, canvas")) {
      if (layer.tagName === "VIDEO" && layer.dataset.scene !== scene) continue;
      // Position both surfaces once. An offset object-position would shift
      // just the film inside its box while the depth and glass stay put.
      Object.assign(layer.style, {
        width: frameWidth + "px",
        height: frameHeight + "px",
        left: ox + "px",
        top: oy + "px",
        maxWidth: "none",
        maxHeight: "none",
        margin: "0",
        objectFit: "fill",
        objectPosition: "center",
      });
      if (layer.tagName === "VIDEO") {
        layer.style.maskImage = extend ? "linear-gradient(90deg,transparent,black 12%)" : "none";
      }
    }
  }

  let fileSignature = "";
  function renderFiles() {
    const signature = JSON.stringify(data.files);
    if (signature === fileSignature) return;
    fileSignature = signature;
    const details = $("#fileList");
    details.hidden = !data.files.length;
    const tree = details.querySelector("div");
    tree.replaceChildren();
    if (!data.files.length) return;
    details.querySelector("summary").textContent =
      (data.files[0].action === "引用" ? "会话引用" : "任务文件") + " · " + data.files.length;
    for (const file of data.files) {
      const row = document.createElement("div");
      row.textContent = file.action + "   " + (file.folder ? file.folder + "/" : "") + file.name;
      tree.append(row);
    }
  }
  function render() {
    dirty = true;
    renderFiles();
    $("#usage").hidden = !live;
    set("#tps", Number.isFinite(data.tps) ? data.tps.toFixed(1) + " tok/s" : "—");
    set("#hit", Number.isFinite(data.cacheHit) ? data.cacheHit.toFixed(1) + "%" : "—");
    set("#split", Number.isFinite(data.cached)
      ? data.cached.toLocaleString() + " / " + (data.input - data.cached).toLocaleString()
      : "—");
    $("#quota").hidden = data.quota.length < 2;
    if (data.quota.length) {
      const q = data.quota[quotaIndex % data.quota.length];
      const period = q.minutes
        ? q.minutes % 1440 === 0
          ? q.minutes / 1440 + " 天"
          : q.minutes / 60 + " 小时"
        : "";
      set("#quota", "额度环周期　" + period + "　·　切换");
    }
    set("#info", errorMessage || (live ? "" : "独立预览 · 未连接客户端"));
  }
  function receiveStatus(next, reset) {
    if (reset) {
      logs = [];
      $("#fileList").open = false;
    }
    if (next.task[0] !== "idle" && (reset || data.task[0] === "idle"))
      ignition = prefs.hudPause ? -10 : clock;
    if (next.task[1] && (reset || next.task[1] !== data.task[1])) {
      logs.push({
        time: new Date().toLocaleTimeString("en-GB", { hour12: false }),
        label: next.task[1],
        kind: next.task[0],
      });
      logs = logs.slice(-9);
    }
    data = next;
    choose();
    render();
  }
  function settings(open) {
    if (!prefs.enabled && open) {
      prefs.enabled = true;
      if (!currentVideo || currentVideo.dataset.scene !== scene) mountVideo(scene);
      layout();
      playback();
      save();
    }
    $("#preferences").hidden = !open;
    $("#restore").setAttribute("aria-expanded", String(open));
  }
  for (const id of ["opacity", "blur", "dim"]) {
    const input = $("#" + id);
    input.value = prefs[id];
    function change() {
      prefs[id] = +input.value;
      input.previousElementSibling.textContent = input.value + (id === "blur" ? " px" : "%");
      save();
      layout();
    }
    input.previousElementSibling.textContent = input.value + (id === "blur" ? " px" : "%");
    $on(input, "input", change);
    input.parentElement.hidden = !live && id !== "dim";
  }
  let stopIntro;
  function showIntro() {
    stopIntro?.();
    settings(false);
    stopIntro = playIgnition(signal, palette[scene].ink);
  }
  function updateIntroButton() {
    $("#intro").setAttribute("aria-checked", String(prefs.intro));
    set("#intro span", prefs.intro ? "开" : "关");
  }
  updateIntroButton();
  $on($("#intro"), "click", () => {
    prefs.intro = !prefs.intro;
    updateIntroButton();
    save();
  });
  $on($("#replay"), "click", showIntro);
  $("#disable").hidden = !live;
  $on($("#disable"), "click", () => {
    prefs.enabled = false;
    save();
    settings(false);
    layout();
    playback();
  });
  $on($("#align"), "click", () => {
    prefs.leftAlign = !prefs.leftAlign;
    save();
    layout();
  });
  $on($("#restore"), "click", () => settings($("#preferences").hidden));
  $on($("#dismiss"), "click", () => settings(false));
  $on($("#quota"), "click", () => {
    quotaIndex++;
    render();
  });
  function toggleMotion(key) {
    prefs[key] = !prefs[key];
    save();
    playback();
    dirty = true;
  }
  $on($("#pause"), "click", () => toggleMotion("pause"));
  $on($("#motion"), "click", () => toggleMotion("hudPause"));
  for (const b of list("[data-scene]"))
    $on(b, "click", () => {
      prefs.mode = b.dataset.scene;
      choose();
      save();
      render();
    });
  $on(
    document,
    "pointerdown",
    (e) => {
      if (!$("#preferences").hidden && !e.composedPath().includes(ui)) settings(false);
    },
    true,
  );
  $on(window, "keydown", (ev) => {
    if (ev.repeat) return;
    if (ev.key === "Escape") settings(false);
    if (!ev.altKey || !ev.shiftKey || ev.ctrlKey || ev.metaKey) return;
    if (ev.code === "KeyO") settings($("#preferences").hidden);
    else if (prefs.enabled && ev.code === "KeyP") toggleMotion("pause");
    else if (prefs.enabled && ev.code === "KeyH") toggleMotion("hudPause");
    else return;
    ev.preventDefault();
  });
  $on(window, "resize", layout);
  $on(document, "visibilitychange", playback);
  const sidebar = document.querySelector("#root [data-app-shell-workspace-row] > aside");
  const observer = new ResizeObserver(layout);
  if (sidebar) observer.observe(sidebar);
  let watchedPane = null, watchedColumn = null;
  const navigation = new MutationObserver(layout);
  if (live) navigation.observe(document.body, {
    subtree: true,
    attributeFilter: ["data-app-shell-active-page"],
  });

  window.__orbitCabin = {
    request() {
      return prefs.enabled && !urls.has(scene + ".mp4") ? scene : "";
    },
    receive(name, ext, part, first, done) {
      if (!names.includes(name) || !["mp4", "jpg"].includes(ext) || scene !== name) return false;
      const key = name + "." + ext;
      if (urls.has(key)) return true;
      if (first) transfers.set(key, []);
      const pieces = transfers.get(key);
      if (!pieces) return false;
      const bytes = Uint8Array.fromBase64
        ? Uint8Array.fromBase64(part)
        : Uint8Array.from(atob(part), (s) => s.charCodeAt(0));
      pieces.push(bytes);
      if (done) {
        urls.set(
          key,
          URL.createObjectURL(new Blob(pieces, { type: ext === "mp4" ? "video/mp4" : "image/jpeg" })),
        );
        transfers.delete(key);
        mountVideo(scene);
        layout();
      }
      return true;
    },
    dispose() {
      lifetime.abort();
      cancelAnimationFrame(raf);
      observer.disconnect();
      navigation.disconnect();
      projector?.dispose();
      base.querySelectorAll("video").forEach((v) => v.pause());
      base.remove();
      ui.remove();
      host.remove();
      root.removeAttribute("data-orbit");
      root.removeAttribute("data-orbit-compact");
      for (const prop of ["tint", "blur", "opacity", "reading-width", "shift"])
        root.style.removeProperty("--orbit-" + prop);
      for (const url of urls.values()) URL.revokeObjectURL(url);
      delete window.__orbitCabin;
    },
  };
  choose();
  playback();
  render();
  animate(0);
  if (prefs.enabled && prefs.intro && !matchMedia("(prefers-reduced-motion:reduce)").matches) {
    if (document.hidden) {
      document.addEventListener("visibilitychange", showIntro, { once: true, signal });
    } else {
      showIntro();
    }
  }
  if (live) {
    try {
      watchClient(receiveStatus, signal);
    } catch {
      errorMessage = "客户端状态不可用";
      render();
    }
  }
})();
