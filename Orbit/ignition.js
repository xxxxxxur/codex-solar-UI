// The eight closed contours are traced from the supplied ChatGPT-Logo.svg.webp.
// Time is in seconds so the launcher and the offline film use the same choreography.
function ignitionArt() {
  const outline = "M-127,-635 -167,-625 -203,-611 -235,-594 -263,-575 -305,-537 -331,-505 -350,-475 -366,-442 -375,-417 -424,-403 -474,-379 -515,-350 -535,-332 -557,-308 -575,-284 -592,-256 -611,-215 -623,-176 -631,-125 -631,-77 -624,-30 -613,8 -593,53 -571,88 -548,116 -555,137 -561,166 -565,223 -561,267 -547,322 -537,347 -515,388 -488,425 -457,457 -428,480 -396,500 -367,514 -330,527 -288,536 -257,539 -212,538 -174,532 -139,566 -106,590 -67,611 -27,626 6,634 48,639 97,638 136,632 172,622 204,609 234,593 266,571 304,536 330,504 349,474 375,415 420,403 442,394 481,373 521,343 560,302 583,269 602,233 622,175 630,124 630,75 624,33 611,-12 592,-54 575,-82 547,-117 554,-138 560,-167 564,-222 560,-268 546,-323 536,-348 514,-389 487,-426 456,-458 430,-479 397,-500 356,-519 318,-531 287,-537 257,-540 211,-539 173,-533 144,-562 105,-591 66,-612 26,-627 -12,-636 -48,-640 -85,-640ZM18,-542 60,-521 86,-501 -176,-350 -188,-340 -194,-330 -197,-319 -198,46 -306,-16 -308,-19 -308,-331 -304,-363 -294,-399 -275,-439 -248,-476 -227,-497 -207,-513 -163,-538 -128,-550 -87,-557 -39,-556 -11,-551ZM197,-47 293,8 307,18 307,326 304,355 293,397 270,444 244,478 207,511 166,535 127,549 85,556 47,556 24,553 -19,541 -61,520 -87,500 175,349 187,339 193,329 196,318ZM139,148 139,272 136,276 -122,425 -156,441 -200,453 -225,456 -256,456 -292,451 -333,438 -356,427 -380,412 -399,397 -423,373 -444,345 -465,304 -478,258 -481,236 -481,196 -479,180 -476,175 -216,326 -204,331 -189,332 -172,326 137,147ZM477,-259 480,-235 480,-198 478,-181 475,-176 217,-326 199,-333 188,-333 171,-327 -138,-148 -140,-149 -140,-273 -137,-277 123,-427 155,-442 199,-454 224,-457 256,-457 291,-452 339,-436 379,-413 398,-398 422,-374 446,-341 465,-302ZM167,-258 422,-112 450,-94 465,-82 501,-43 516,-20 532,14 539,35 546,69 547,121 540,161 526,200 504,238 476,271 439,301 392,325 390,324 390,20 384,0 373,-12 58,-194ZM-398,-324 -390,-325 -391,-20 -385,-1 -374,11 -59,193 -168,257 -414,116 -452,92 -469,78 -501,43 -519,15 -534,-18 -543,-49 -547,-72 -548,-121 -543,-153 -530,-194 -505,-239 -475,-274 -437,-304ZM-1,-161 139,-80 139,79 0,160 -140,79 -140,-80Z";
  const mark = new Path2D(outline);
  const traces = outline.match(/M[^Z]+Z/g).map((d) => {
    const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    path.setAttribute("d", d);
    return { path, length: path.getTotalLength(), stroke: new Path2D(d) };
  });
  const tau = 2 * Math.PI;
  const ice = "#aeeaff";
  const gold = "#ffcb92";
  const snow = "#effaff";
  function ease(t, a, b) {
    const k = Math.min(1, Math.max(0, (t - a) / (b - a)));
    return k * k * (3 - 2 * k);
  }

  // A fixed star field avoids shimmer, including when the window is resized.
  let seed = 719;
  function random() {
    seed = (seed * 16807) % 2147483647;
    return seed / 2147483647;
  }
  const stars = Array.from({ length: 480 }, () => [random() * tau, random(), random()]);

  return function paint(ctx, t, accent = "#a4caff") {
    const { width, height } = ctx.canvas;
    const unit = Math.min(width / 1260, height / 1080);
    const reach = Math.hypot(width, height) / (2 * unit);
    const birth = ease(t, 0, 0.76);
    const flare = Math.exp(-(((t - 3.17) / 0.14) ** 2));
    const exit = ease(t, 3.17, 4.94);
    const aperture = reach * 1.14 * Math.pow(exit, 1.36);
    const visible = 1 - ease(t, 3.93, 4.98);

    function glow(x, y, radius, color, power, squeeze = 1) {
      if (power <= 0) return;
      ctx.save();
      ctx.translate(x, y);
      ctx.scale(1, squeeze);
      const gradient = ctx.createRadialGradient(0, 0, 0, 0, 0, radius);
      gradient.addColorStop(0, color);
      gradient.addColorStop(0.24, color + "70");
      gradient.addColorStop(1, color + "00");
      ctx.fillStyle = gradient;
      ctx.globalAlpha = Math.min(1, power);
      ctx.fillRect(-radius, -radius, radius * 2, radius * 2);
      ctx.restore();
    }

    function ring(radius, start, span, weight, color, alpha) {
      ctx.beginPath();
      ctx.arc(0, 0, radius, start, start + span);
      ctx.strokeStyle = color;
      ctx.lineWidth = weight;
      ctx.globalAlpha = alpha;
      ctx.stroke();
    }

    function glint(x, y, r, color, alpha) {
      glow(x, y, r * 3, color, alpha * 0.75);
      ctx.fillStyle = snow;
      ctx.globalAlpha = alpha;
      ctx.beginPath();
      ctx.moveTo(x - r * 1.8, y);
      ctx.lineTo(x - r * 0.14, y - r * 0.14);
      ctx.lineTo(x, y - r);
      ctx.lineTo(x + r * 0.14, y - r * 0.14);
      ctx.lineTo(x + r * 1.8, y);
      ctx.lineTo(x + r * 0.14, y + r * 0.14);
      ctx.lineTo(x, y + r);
      ctx.lineTo(x - r * 0.14, y + r * 0.14);
      ctx.fill();
    }

    ctx.save();
    ctx.resetTransform();
    ctx.clearRect(0, 0, width, height);
    ctx.translate(width / 2, height / 2);
    ctx.scale(unit, unit);
    ctx.fillStyle = "#020712";
    ctx.fillRect(-reach, -reach, 2 * reach, 2 * reach);
    ctx.globalCompositeOperation = "lighter";
    glow(0, 0, 860, accent, 0.22 * birth);
    glow(-200, 80, 660, "#326cfe", 0.2 * birth, 0.46);
    glow(220, -115, 460, "#8471ff", 0.12 * birth, 0.68);
    const launch = ease(t, 2.85, 3.75);
    for (const [angle, distance, weight] of stars) {
      const radius = 25 + (distance * reach + weight * t * 26) * (1 + launch * 1.8);
      const a = angle + t * 0.014;
      const x = radius * Math.cos(a);
      const y = radius * Math.sin(a);
      ctx.globalAlpha = birth * (0.2 + 0.75 * weight) * ease(radius, 110, 290);
      ctx.fillStyle = weight > 0.89 ? gold : ice;
      const size = 0.7 + weight ** 5 * 2;
      if (t > 2.9) {
        const tail = 0.003 + launch * (1 - exit) * weight * 0.36;
        ctx.beginPath();
        ctx.moveTo(x, y);
        ctx.lineTo(x * (1 - tail), y * (1 - tail));
        ctx.strokeStyle = ice;
        ctx.lineWidth = size * 0.65;
        ctx.stroke();
      } else {
        ctx.fillRect(x, y, size, size);
      }
    }

    // The inclined orbits spin independently of the four calibrated rings.
    ctx.save();
    const unfold = 0.08 + 0.92 * birth + exit * 1.55;
    ctx.scale(unfold, unfold);
    ctx.rotate(-0.32 + 0.16 * t + launch * 0.94);
    for (let j = 0; j < 3; j++) {
      ctx.save();
      ctx.rotate((j * tau) / 3 - 0.4 * t);
      const progress = ease(t, 0.12 + j * 0.09, 1.3 + j * 0.21);
      ctx.scale(1, 0.18 + 0.61 * ease(t, 0.2, 2.2) + 0.1 * Math.cos(j + t));
      ring(384, 0, tau * progress, 1, ice, 0.37);
      ring(384, 0, Math.PI * progress, 1.7, accent, 0.58);
      const a = t * 0.8 + j;
      glint(384 * Math.cos(a), 384 * Math.sin(a), 8, gold, progress);
      ctx.restore();
    }
    for (let j = 0; j < 4; j++) {
      const direction = j % 2 ? -1 : 1;
      const radius = [176, 207, 259, 307][j] + (1 - ease(t, 0.18 + j * 0.06, 1.36)) * j * 65;
      const phase = t * 0.27 * direction + j + launch * direction;
      const progress = ease(t, 0.04 + j * 0.08, 1.25 + j * 0.19);
      ring(radius, phase, tau * progress, 1.2, accent, 0.49);
      for (let k = 0; k < 6; k++) {
        const a = phase + (k * tau) / 6;
        ring(radius + 6, a, 0.37 * progress, 2.8, ice, 0.77);
        ring(radius + 6, a + 0.395, 0.036 * progress, 3.1, gold, 0.95);
        if (j === 2) ring(radius - 5, a + 0.13, 0.71 * progress, 1.7, snow, 0.88);
      }
      ctx.beginPath();
      for (let k = 0; k < 144 * progress; k++) {
        const a = phase + (k * tau) / 144;
        const d = radius + 10;
        const end = d + (k % 12 === 0 ? 16 : k % 3 === 0 ? 8 : 3);
        ctx.moveTo(d * Math.cos(a), d * Math.sin(a));
        ctx.lineTo(end * Math.cos(a), end * Math.sin(a));
      }
      ctx.globalAlpha = 0.65;
      ctx.strokeStyle = accent;
      ctx.lineWidth = 1.25;
      ctx.stroke();
    }
    ctx.restore();

    // Use the measured length of each contour for both the stroke and its moving tip.
    const spark = Math.exp(-(((t - 0.2) / 0.32) ** 2));
    glow(0, 0, 640, snow, spark, 0.006);
    glow(0, 0, 176, ice, spark, 0.75);
    ctx.save();
    const scale = (0.17 + 0.036 * birth) * (1 - 0.14 * ease(t, 2.78, 3.13) + exit * 6);
    ctx.scale(scale, scale);
    ctx.rotate(-0.24 * (1 - ease(t, 0.25, 2.4)));
    const fill = ease(t, 1.55, 2.64);
    const fade = 1 - ease(t, 3.15, 3.52);
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.fillStyle = ice;
    ctx.globalAlpha = fill * fade * 0.89;
    ctx.fill(mark, "evenodd");
    traces.forEach(({ path, length, stroke }, i) => {
      const progress = ease(t, 0.25 + (i % 4) * 0.12, 1.94 + (i % 3) * 0.22);
      if (progress <= 0 || fade === 0) return;
      ctx.setLineDash([length * progress, length + 5]);
      ctx.lineWidth = 8;
      ctx.globalAlpha = fade * 0.94;
      ctx.strokeStyle = snow;
      ctx.shadowColor = accent;
      ctx.shadowBlur = 13 * unit;
      ctx.stroke(stroke);
      ctx.shadowBlur = 0;
      if (progress < 1) {
        const p = path.getPointAtLength(length * progress);
        glint(p.x, p.y, 41, i % 2 ? ice : gold, 0.94);
      }
    });
    ctx.restore();
    glow(0, 0, 435, ice, 0.19 * fill * fade);
    glow(0, 0, 1060, ice, flare, 0.015);
    glow(0, 0, 660, snow, flare);
    glow(0, 0, 470, gold, 0.64 * flare, 0.28);
    const label = ease(t, 0.66, 1.6) * (1 - ease(t, 2.8, 3.17));
    ctx.globalAlpha = label;
    ctx.textAlign = "center";
    ctx.font = "500 18px Consolas, monospace";
    ctx.fillStyle = ice;
    ctx.fillText("P R O J E C T     /     A S T R A", 0, 426);
    for (const sign of [-1, 1]) {
      const x = sign * (482 + 96 * ease(t, 0.4, 2.7));
      ctx.globalAlpha = label * 0.56;
      ctx.fillRect(sign > 0 ? 410 : x + 20, -0.5, Math.abs(x) - 430, 1);
      glint(x, 0, 9, gold, label);
    }

    // Reveal the live window itself. No screenshot, second video or synthetic client state.
    if (aperture > 0) {
      ctx.globalCompositeOperation = "destination-out";
      ctx.globalAlpha = 1;
      const mask = ctx.createRadialGradient(0, 0, aperture * 0.81, 0, 0, aperture);
      mask.addColorStop(0, "#000");
      mask.addColorStop(1, "transparent");
      ctx.fillStyle = mask;
      ctx.fillRect(-reach, -reach, 2 * reach, 2 * reach);
      ctx.globalCompositeOperation = "lighter";
      glow(0, 0, 470, ice, flare);
      glow(0, 0, 850, snow, flare, 0.018);
      ring(aperture * 0.91, 0, tau, 3, ice, visible);
      for (let j = 0; j < 6; j++) {
        ring(aperture * 0.91 + 8, (j * tau) / 6 + t, 0.72, 1.7, gold, visible);
      }
    }
    ctx.restore();
  };
}

function playIgnition(signal, accent) {
  const canvas = document.createElement("canvas");
  canvas.id = "orbit-ignition";
  canvas.style.cssText =
    "position:fixed;inset:0;width:100%;height:100%;z-index:2147483646;background:transparent";
  const ctx = canvas.getContext("2d");
  const paint = ignitionArt();
  const lifecycle = new AbortController();
  const start = performance.now();
  let frame;
  function stop() {
    cancelAnimationFrame(frame);
    canvas.remove();
    lifecycle.abort();
    signal.removeEventListener("abort", stop);
  }
  function tick(now) {
    const t = Math.max(0, now - start) / 1000;
    if (t >= 5 || document.hidden) return stop();
    const ratio = Math.min(devicePixelRatio, 1920 / Math.max(innerWidth, innerHeight, 1));
    const width = Math.max(1, Math.round(innerWidth * ratio));
    const height = Math.max(1, Math.round(innerHeight * ratio));
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
    }
    paint(ctx, t, accent);
    canvas.style.opacity = String(Math.min(1, (5 - t) / 0.32));
    frame = requestAnimationFrame(tick);
  }
  signal.addEventListener("abort", stop, { once: true });
  for (const event of ["pointerdown", "keydown", "visibilitychange"]) {
    document.addEventListener(event, stop, { capture: true, signal: lifecycle.signal });
  }
  document.body.append(canvas);
  tick(start);
  return stop;
}

