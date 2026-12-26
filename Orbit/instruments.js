// Screen-printed light, in local coordinates on the pressure pane. (0,0)
// is the moving signal, not the centre of a rectangular UI container.
function instrumentArt() {
  const art = document.createElement("canvas");
  art.width = 1800;
  art.height = 1260;
  const pen = art.getContext("2d");
  const tau = Math.PI * 2;
  const white = "#f7fdff";
  const warm = "#ffddad";
  const number = new Intl.NumberFormat("en", { notation: "compact", maximumFractionDigits: 1 });
  const metric = (n) => (Number.isFinite(n) ? number.format(n) : "—");
  const level = {
    none: 1,
    minimal: 2,
    low: 3,
    medium: 5,
    high: 7,
    xhigh: 9,
    extra_high: 9,
    max: 10,
    ultra: 10,
    persistent: 8,
  };
  let ink;
  let gain = 1;
  const clamp = (value) => Math.max(0, Math.min(1, value));
  const smooth = (value) => clamp(value) ** 2 * (3 - 2 * clamp(value));
  function tint(from, to, blend) {
    const channels = [1, 3, 5].map((i) => {
      const start = parseInt(from.slice(i, i + 2), 16);
      const end = parseInt(to.slice(i, i + 2), 16);
      return Math.round(start + (end - start) * blend)
        .toString(16)
        .padStart(2, "0");
    });
    return "#" + channels.join("");
  }
  function point(r, theta) {
    return [r * Math.cos(theta), r * Math.sin(theta)];
  }
  function stroke(alpha, width, color) {
    pen.strokeStyle = color || ink;
    pen.lineWidth = width;
    pen.globalAlpha = alpha * gain;
    pen.stroke();
  }
  function line(points, alpha = 0.6, width = 1, color = ink) {
    pen.beginPath();
    for (const p of points) pen.lineTo(...p);
    stroke(alpha, width, color);
  }
  function arc(r, start = 0, span = tau, alpha = 0.65, width = 1, color = ink) {
    pen.beginPath();
    pen.arc(0, 0, r, start, start + span);
    stroke(alpha, width, color);
  }
  function dot(x, y, size = 2, alpha = 0.9, color = white) {
    pen.fillStyle = color;
    pen.globalAlpha = alpha * gain;
    pen.beginPath();
    pen.arc(x, y, size, 0, tau);
    pen.fill();
  }
  function star(x, y, r, alpha) {
    pen.save();
    pen.translate(x, y);
    pen.globalAlpha = alpha * gain;
    pen.fillStyle = white;
    pen.beginPath();
    for (let i = 0; i < 8; i++) pen.lineTo(...point(i % 2 ? r * 0.18 : r, (i * tau) / 8));
    pen.fill();
    pen.restore();
  }
  function type(value, x, y, size = 12, alpha = 0.85, color = white, align = "left") {
    pen.font = "500 " + size + 'px "Cascadia Mono", Consolas, "Microsoft YaHei UI", monospace';
    pen.globalAlpha = alpha * gain;
    pen.fillStyle = color;
    pen.textAlign = align;
    pen.textBaseline = "middle";
    pen.fillText(value, x, y);
  }
  function ticks(radius, count, length, start, span, alpha, major = 5) {
    pen.beginPath();
    for (let i = 0; i < count; i++) {
      const angle = start + (i * span) / count;
      pen.moveTo(...point(radius, angle));
      pen.lineTo(...point(radius + (i % major === 0 ? length * 2.5 : length), angle));
    }
    stroke(alpha, 1, ink);
  }
  function route(r, a, start, end, alpha) {
    const elbow = point(r, a);
    line([point(r - 21, a), elbow, [start, elbow[1]], [end, elbow[1]]], alpha);
    dot(...elbow, 1.7, alpha);
    return elbow[1];
  }

  function aperture(t, power, fast, opening, active) {
    pen.save();
    pen.scale(opening, opening);
    // A fine astrolabe remains on the glass between turns.
    arc(46, 0, tau, 0.33, 0.85, white);
    arc(51, 0, tau, 0.43);
    ticks(53, 60, 2, t * 0.055, tau, 0.75);
    arc(73, -t * 0.15, 4.7, 0.57, 0.85);
    arc(75, -t * 0.15 + 0.28, 1.52, 0.8, 2, white);
    for (let i = 0; i < 4; i++) {
      const a = (i * tau) / 4;
      line([point(27, a), point(41, a)], 0.8, 1.2, white);
      dot(...point(46, a), 1.4, 0.9);
    }
    for (let i = 0; i < 3; i++) {
      const a = t * 0.26 + (i * tau) / 3;
      arc(88, a, 1.65, 0.65, 1.2);
      arc(92, a + 0.15, 0.64, 0.74, 2.3);
      star(...point(88, a + 1.65), 5, 0.87);
    }
    pen.restore();
    if (active > 0.001) {
      gain = active;
      pen.save();
      pen.scale(opening, opening);
      const radius = 119 + power * 2.7 - fast * 18;
      ticks(radius, 180, 3.1, -t * 0.09, tau, 0.83, 10);
      arc(radius - 4, 0, tau, 0.75, 1.1, white);
      arc(radius + 10, 0, tau, 0.4);
      for (let j = 0; j < 6; j++) {
        const angle = (j * tau) / 6 - t * 0.19;
        arc(radius - 11, angle, 0.54, 0.67, 3, j % 2 ? ink : white);
        arc(radius - 11, angle + 0.61, 0.033, 0.95, 3.4);
        line([point(radius + 5, angle), point(radius + 17, angle)], 0.7, 1.25);
      }
      const sweep = t * 0.53;
      for (let n = 0; n < 18; n++) arc(110, sweep - n * 0.039, 0.04, 0.86 * (1 - n / 18), 2.8, white);
      star(...point(110, sweep), 7, 1);
      pen.restore();
      gain = 1;
    }
  }

  // Each orbital family has a different silhouette even with the task idle.
  // Keep its phase running while folded so it can reopen without a jump.
  function constellation(t, power, fast, persist, pulse) {
    const spread = 0.5 + power * 0.058 + pulse * 0.1;
    pen.save();
    pen.scale(spread, spread);
    pen.rotate(0.14 * power - 0.73 + fast * 0.55);
    for (let i = 0; i < 3; i++) {
      gain = [1, smooth((power - 2) / 3), persist][i];
      if (!gain) continue;
      pen.save();
      pen.rotate([-0.41, 0.65, -0.12][i] + 0.11 * Math.sin(t * 0.31 + i));
      const major = [389, 258, 467][i];
      const minor = [84 + power * 9, 191, 217][i];
      pen.beginPath();
      pen.ellipse(0, 0, major, minor, 0, 0, tau);
      stroke(i === 0 ? 0.6 : 0.39, 1, ink);
      for (let j = 0; j < 4; j++) {
        const a = t * (i === 0 ? 0.123 : -0.088) + (j * tau) / 4 + i;
        pen.beginPath();
        pen.ellipse(0, 0, major, minor, 0, a - 0.23, a);
        stroke(0.8, 1.6, white);
        star(major * Math.cos(a), minor * Math.sin(a), j % 2 === 0 ? 7 : 4, 0.9);
      }
      pen.restore();
    }
    pen.restore();

    // A compass folds into three inclined gyroscope hoops.
    gain = 1 - smooth((power - 3) / 2);
    if (gain) {
      const r = 62 + power * 19;
      for (let i = 0; i < 4; i++) {
        const a = (i * tau) / 4 + 0.16 * Math.sin(t);
        line([point(r - 19, a - 0.18), point(r, a), point(r - 19, a + 0.18)], 0.9, 2, white);
        line([point(r + 6, a), point(r + 31, a)], 0.8, 1.3);
      }
    }
    gain = smooth((power - 3) / 2) * (1 - smooth((power - 5) / 2));
    if (gain) {
      for (let i = 0; i < 3; i++) {
        pen.save();
        pen.rotate((i * tau) / 6 + t * 0.16);
        const radius = 162 + 9 * Math.sin(t + i);
        pen.beginPath();
        pen.ellipse(0, 0, radius, 69 + 17 * Math.sin(t * 0.61 + i), 0, 0, tau);
        stroke(0.76, 1.7);
        star(radius, 0, 8, 0.9);
        star(-radius, 0, 5, 0.85);
        pen.restore();
      }
    }

    // Segmented iris, then a counter-rotating stellar corona.
    gain = smooth((power - 5) / 2);
    if (gain) {
      const radius = 121 + power * 8 + 12 * pulse;
      ticks(radius, 120, 3, -t * 0.09, tau, 0.78, 10);
      for (let i = 0; i < 6; i++) {
        const a = t * 0.21 + (i * tau) / 6;
        arc(radius - 8, a, 0.69, 0.85, 3.2);
        arc(radius - 14, a + 0.06, 0.34, 0.9, 1.4, white);
        line(
          [point(radius - 8, a + 0.69), point(radius + 10, a + 0.78), point(radius + 10, a + 0.91)],
          0.8,
          1.4,
        );
        star(...point(radius + 10, a + 0.91), 6, 0.95);
      }
    }
    gain = smooth((power - 7) / 2);
    if (gain) {
      for (let i = 0; i < 48; i++) {
        const a = (i * tau) / 48 - t * 0.13;
        const tip = 222 + Math.pow(Math.cos(4 * a + t), 8) * 59 + 11 * Math.sin(t * 1.2 + i);
        line([point(211, a), point(tip, a + 0.028)], 0.68, i % 3 ? 1 : 2);
        if (i % 6 === 0) star(...point(tip, a + 0.028), 7, 0.96);
      }
      arc(220, 0, tau, 0.45);
    }
    gain = smooth(power - 9);
    if (gain) {
      for (let i = 0; i < 8; i++) {
        const a = t * 0.09 + (i * tau) / 8;
        line([point(235, a - 0.17), point(321, a), point(235, a + 0.17)], 0.7, 1.25);
        star(...point(321, a), 9, 0.89);
      }
    }
    gain = fast;
    if (gain) {
      for (let i = 0; i < 5; i++) {
        const a = (i * tau) / 5 + t * 0.85;
        arc(154, a - 0.64, 0.64, 0.83, 2.6, warm);
        line([point(138, a), point(155, a + 0.14), point(172, a)], 0.95, 3, warm);
      }
    }
    gain = persist;
    if (gain) {
      ticks(265, 144, 3, t * 0.055, tau, 0.66);
      for (let i = 0; i < 3; i++) arc(260, (i * tau) / 3 - t * 0.23, 1.45, 0.82, 2);
    }
    gain = 1;
  }

  function telemetry(t, data, quota, power, name, pulse) {
    // Two satellites: quota above Astra, token budget on the lower limb.
    pen.save();
    pen.translate(104 + power * 6 + pulse * 18, -175 - power * 6);
    ticks(53, 60, 2.1, t * 0.06, tau, 0.7);
    arc(47, 0, tau, 0.39);
    arc(41, 0, tau, 0.29, 2);
    if (quota) arc(41, -Math.PI / 2, (tau * quota.left) / 100, 0.99, 3.8, white);
    arc(60, -2.56, 1.7, 0.87, 1.4);
    type(quota ? Number(quota.left.toFixed(1)) + "%" : "—", 0, -4, 19, 0.95, white, "center");
    type("剩余额度", 0, 14, 10, 0.79, ink, "center");
    if (quota?.minutes)
      type(
        quota.minutes % 1440 === 0 ? quota.minutes / 1440 + " D" : quota.minutes / 60 + " H",
        69,
        -9,
        12,
        0.85,
      );
    line(
      [
        [46, 0],
        [90, 0],
        [106, -16],
      ],
      0.56,
    );
    pen.restore();

    // A paired readout on the upper limb, clear of the file tree.
    pen.save();
    if (name === "Terra") pen.translate(-26, -19);
    const rate = Number.isFinite(data.tps) ? data.tps.toFixed(1) : "—";
    const hit = Number.isFinite(data.cacheHit) ? data.cacheHit.toFixed(1) + "%" : "—";
    line([[-304, -231], [-149, -231], [-132, -214]], 0.65);
    type("≈ TPS", -302, -243, 12, 0.93, ink);
    type("CACHE", -221, -243, 12, 0.93, ink);
    type(rate, -302, -215, 17, 0.95);
    type(hit, -221, -215, 17, 0.95);
    if (Number.isFinite(data.cacheHit)) {
      line([[-221, -231], [-221 + 0.72 * data.cacheHit, -231]], 0.98, 2.4, white);
    }

    pen.restore();
    // Clear the rising window sills without moving the central sight.
    const lift = { Luna: 45, Terra: 54 }[name] || 0;
    const percent = data.context;
    const a = 1.83;
    arc(204, a, 0.78, 0.41, 2);
    if (Number.isFinite(percent)) arc(204, a, (0.78 * percent) / 100, 0.9, 4, white);
    ticks(209, 37, 3, a, 0.78, 0.7, 6);
    const y = route(254, 2.27 + lift * 0.003, -241, -367, 0.72);
    type("CONTEXT", -360, y - 14, 12, 0.91, ink);
    type(
      Number.isFinite(percent) ? percent.toFixed(1) + "%" : "—",
      -238,
      y - 15,
      17,
      0.92,
      white,
      "right",
    );
    const fraction =
      Number.isFinite(data.used) && data.capacity
        ? metric(data.used) + " / " + metric(data.capacity)
        : "—";
    type(fraction, -360, y + 15, 13, 0.87);
    pen.save();
    pen.translate(name === "Terra" ? -53 : 0, -lift);
    line(
      [
        [-142, 210],
        [-119, 233],
        [22, 233],
      ],
      0.68,
    );
    type("TOKENS", -115, 220, 12, 0.85, ink);
    type(metric(data.total), 16, 217, 17, 0.93, white, "right");
    type("IN " + metric(data.input) + "   OUT " + metric(data.output), -114, 248, 12, 0.82);
    pen.restore();
    const mode = [
      data.fast ? "FAST" : "",
      data.persistent ? "PERSISTENT" : "",
      data.effort === "persistent" ? "" : data.effort?.toUpperCase(),
    ].filter(Boolean);
    if (mode.length) {
      type(mode.join("  /  "), -44, -214 - pulse * 14, 14, 0.94, white, "center");
      for (let n = 0; n < 10; n++)
        line(
          [
            [-90 + n * 9, -197],
            [-87 + n * 9, -204],
          ],
          0.2 + 0.74 * clamp(power - n),
          3,
        );
    }
  }
  function activity(t, data, logs, name, symbol) {
    // Keep the label above the luminous centre of the deep-space gate.
    pen.save();
    if (name === "Terra") pen.translate(79, 0);
    const y = route(name === "Astra" ? 346 : 263, 3.92, -294, -448, 0.75);
    type(name.toUpperCase() + "   /   " + symbol, -441, y - 17, 14, 0.91, ink);
    type(data.task[1] || "工作日志", -441, y + 19, 16, 0.95);
    dot(-451, y + 19, 2.6, 0.65 + Math.sin(3 * t) * 0.27);
    const recent = logs.slice(data.persistent ? -6 : -4);
    recent.forEach(({ label, time }, index) => {
      const row = y + 44 + index * 18;
      const gain = 0.58 + (0.4 * (index + 1)) / recent.length;
      type(time, -442, row, 12, gain, ink);
      type(label, -368, row, 13, gain);
    });
    if (data.persistent) {
      for (let i = 0; i < logs.length; i++) dot(-462, y + 44 + i * 10, 1.55, 0.75);
    }
    pen.restore();

    // File labels come only from watchClient. The branching line remains
    // unfilled so the ship, cloud bands and reflected light show through.
    if (data.files.length) {
      const files = data.files.slice(0, 4);
      const top = data.persistent ? 53 : 30;
      const x = -421;
      line(
        [
          [x, top - 13],
          [x + 108, top - 13],
          [x + 137, top - 42],
          [-218, top - 42],
        ],
        0.69,
      );
      type(files[0].action === "引用" ? "会话引用" : "任务文件", x, top - 28, 13, 0.91, ink);
      line(
        [
          [x, top - 1],
          [x, top + 21 * (files.length - 1)],
        ],
        0.6,
      );
      for (const [i, f] of files.entries()) {
        const row = top + i * 21;
        line(
          [
            [x, row],
            [x + 14, row],
          ],
          0.76,
        );
        dot(x + 14, row, 1.7);
        const path = f.folder ? f.folder + "/" + f.name : f.name;
        type(path.length > 24 ? "…" + path.slice(-23) : path, x + 21, row, 13, i === 0 ? 0.98 : 0.75);
      }
    }
  }

  // The central signal stays clear. The changing work glyph is on a
  // smaller instrument opposite the logs on Terra, at ten o'clock elsewhere.
  function glyph(t, kind, name) {
    pen.save();
    pen.translate(name === "Terra" ? 244 : -216, -118);
    arc(57, -t * 0.23, 4.85, 0.54);
    arc(61, t * 0.17, 1.6, 0.71, 2);
    if (kind === "web") {
      const points = Array.from({ length: 12 }, (_, i) => point(18 + i * 2.45, 2.4 * i + t * 0.12));
      for (let i = 0; i < points.length; i++) {
        line([points[i], points[(i + 3) % 12]], 0.52);
        dot(...points[i], 1.4 + Math.sin(t + i) * 0.75);
      }
    } else if (kind === "image") {
      const y = 30 * Math.sin(t * 0.82);
      line(
        [
          [-39, -30],
          [39, -30],
          [39, 30],
          [-39, 30],
          [-39, -30],
        ],
        0.95,
        1.6,
      );
      pen.save();
      pen.beginPath();
      pen.rect(-39, -30, 78, y + 30);
      pen.clip();
      dot(15, -14, 5);
      for (let i = 0; i < 4; i++)
        line(
          [
            [-39, 18 + i * 5],
            [-18, -9 + i * 6],
            [0, 11 + i * 5],
            [18, 1 + i * 4],
            [39, 21 + i * 6],
          ],
          0.8,
        );
      pen.restore();
      line(
        [
          [-46, y],
          [46, y],
        ],
        0.98,
        1.7,
        white,
      );
    } else if (kind === "code") {
      const rows = ["orbit(t) {", " θ = t*τ", " x = cos θ", " y = sin θ", " ↳ (x,y)", "}"];
      for (let i = 0; i < rows.length; i++) {
        const y = ((i * 14 + 84 - ((t * 12) % 84)) % 84) - 42;
        type(rows[i], -31, y, 11, 1 - Math.pow(y / 42, 4));
      }
    } else if (kind === "files") {
      line(
        [
          [-35, -35],
          [-12, -35],
          [-4, -26],
          [34, -26],
          [34, -15],
          [-35, -15],
          [-35, -35],
        ],
        0.83,
        1.5,
      );
      line(
        [
          [-24, -15],
          [-24, 31],
        ],
        0.72,
      );
      for (let i = 0; i < 3; i++) {
        const y = 3 + i * 14;
        line(
          [
            [-24, y],
            [-10, y],
          ],
          0.64,
        );
        line(
          [
            [-7, y],
            [27 - i * 6, y],
          ],
          0.85,
          2.6,
        );
      }
    } else {
      for (let i = 0; i < 3; i++) {
        pen.beginPath();
        pen.ellipse(0, 0, 46, 15, t * 0.25 + (i * Math.PI) / 3, 0, tau);
        stroke(0.8, 1, ink);
      }
      star(0, 0, 10, 0.94);
    }
    pen.restore();
  }

  let phase = 0,
    previousTime = 0,
    start = 0,
    carry = 0,
    pulse = 0;
  let current, origin, target;
  let sweeps = [];
  return function draw(time, state, logs, shot, quota, age, paused) {
    const kind = state.task[0];
    const next = {
      power: level[state.effort] || 3,
      fast: Number(state.fast),
      persist: Number(state.persistent),
      active: Number(kind !== "idle"),
      [kind]: 1,
    };
    // Retarget from what is actually on screen, including partially opened
    // rings and glyphs. Never multiply the accumulated clock by a new speed.
    if (!target) {
      current = origin = target = next;
      start = time - 2;
    } else if (
      !target[kind] ||
      target.power !== next.power ||
      target.fast !== next.fast ||
      target.persist !== next.persist
    ) {
      if (!paused) {
        const outward = next.power + next.active >= current.power + current.active;
        sweeps.push({ time, outward });
      } else {
        sweeps = [];
      }
      carry = pulse;
      origin = current;
      target = next;
      start = paused ? time - 2 : time;
    }
    const progress = clamp((time - start) / 1.12);
    const blend = smooth(progress);
    current = {};
    for (const key of new Set([...Object.keys(origin), ...Object.keys(target)])) {
      current[key] = (origin[key] || 0) * (1 - blend) + (target[key] || 0) * blend;
    }
    const { power, fast, persist, active } = current;
    const residual = carry * (1 - smooth(progress * 2));
    pulse = residual + (1 - residual) * Math.sin(Math.PI * progress) ** 2;
    phase += (time - previousTime) * (0.52 + power * 0.095 + fast * 1.1 + pulse * 2.5);
    previousTime = time;
    ink = tint(tint(shot.ink, "#96ffe5", persist), "#ffbf72", fast);
    pen.setTransform(1.5, 0, 0, 1.5, 900, 630);
    pen.clearRect(-600, -420, 1200, 840);
    constellation(phase, power, fast, persist, pulse);
    const opening = 0.53 + power * 0.063 + active * 0.13 - fast * 0.12 - pulse * 0.11;
    aperture(phase, power, fast, opening, active);
    // Let earlier light fronts dissipate rather than teleport on rapid changes.
    sweeps = sweeps.filter((wave) => time - wave.time < 1.12);
    for (const wave of sweeps) {
      const travel = (time - wave.time) / 1.12;
      const intensity = Math.sin(Math.PI * travel) ** 2;
      const radius = 43 + 277 * (wave.outward ? travel : 1 - travel);
      arc(radius, 0, tau, 0.85 * intensity, 2.5, white);
      ticks(radius + 5, 96, 5, phase * 0.22, tau, intensity);
    }
    telemetry(phase, state, quota, power, shot.name, pulse);
    activity(phase, state, logs, shot.name, shot.code);
    for (const key of Object.keys(current)) {
      if (["power", "fast", "persist", "active", "idle"].includes(key) || current[key] < 0.001) continue;
      gain = current[key];
      glyph(phase, key, shot.name);
    }
    gain = 1;
    if (active && age < 1.45) arc(35 + age * 177, 0, tau, active * 0.73 * (1 - age / 1.45), 2.2, white);
    return art;
  };
}
