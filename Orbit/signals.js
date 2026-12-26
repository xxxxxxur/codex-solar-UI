// UI controls, activity labels, typed file references and client usage reports.
// Only count visible assistant characters. Never store text or inspect tool output.
function watchClient(onChange, signal) {
  const samples = new Map();
  const turns = new Map();
  const limits = new Map();
  const valid = (n) => Number.isSafeInteger(n) && n >= 0;
  const numeric = (n) => (valid(n) ? n : null);
  const visible = (el) =>
    el &&
    el.getClientRects().length &&
    !el.closest('[hidden],[aria-hidden="true"],[data-app-shell-active-page="false"]') &&
    getComputedStyle(el).visibility !== "hidden";
  const one = (root, selector) => [...root.querySelectorAll(selector)].find(visible);
  const last = (root, selector) => [...root.querySelectorAll(selector)].reverse().find(visible);
  const selected = '[data-app-action-sidebar-thread-selected="true"][data-app-action-sidebar-thread-id]';
  const short = (el) => (el?.getAttribute("aria-label") || el?.textContent || "").trim().slice(0, 90);
  const summary = (x) => (x || "").replace(/\s+/g, " ").trim().slice(0, 90);
  const splitKey = (host, id) => (id?.startsWith(host + ":") ? id : host + ":" + id);
  let previous = "",
    activeKey = "",
    lastTurn = "",
    interval;
  let lastMode = "",
    observedFast = false,
    lastActivity = null,
    stale = null;

  function remember(cache, key, value) {
    cache.delete(key);
    cache.set(key, value);
    if (cache.size > 96) cache.delete(cache.keys().next().value);
  }
  // Only retain the last folder and filename. Never turn a reported path
  // into a file read, URL, or HTML. A directory label is not an absolute path.
  function recordFile(list, path, action) {
    if (typeof path !== "string" || !path || path.length > 2048) return;
    if (/^[a-z]{2,}:|[\x00-\x1f\u202a-\u202e\u2066-\u2069]/i.test(path)) return;
    const parts = path
      .replace(/\\/g, "/")
      .replace(/[:#]L?\d+(?::\d+)?$/, "")
      .split("/");
    const name = parts.pop();
    if (!name || name.length > 255 || /[?*<>|]/.test(name)) return;
    const parent = parts.pop() || "";
    const folder = /^[A-Z]:$/i.test(parent) ? "" : parent;
    const previous = list.findIndex((file) => file.folder === folder && file.name === name);
    if (previous >= 0) list.splice(previous, 1);
    list.unshift({ folder, name, action });
    if (list.length > 12) list.length = 12;
  }

  function updateItem(entry, item, started) {
    if (!item) return;
    let kind = "";
    if (item.type === "fileChange") {
      kind = "edit";
      for (const file of item.changes || []) {
        const action = { add: "新增", delete: "删除", update: "修改" }[file.kind?.type] || "变更";
        recordFile(entry.files, file.path, action);
        if (file.kind?.move_path) recordFile(entry.files, file.kind.move_path, "移动");
      }
    } else if (item.type === "commandExecution") {
      kind = "command";
      for (const action of item.commandActions || []) {
        if (action.type !== "read") continue;
        recordFile(entry.files, action.path || action.name, "读取");
        kind = "file";
      }
    } else if (item.type === "webSearch") kind = "web_search";
    else if (item.type === "imageGeneration") kind = "image_gen";
    if (kind && started) {
      entry.operation = { id: item.id, kind, at: Date.now() };
    } else if (!started && entry.operation?.id === item.id) {
      entry.operation = null;
    }
  }

  function onReport(event) {
    if (event.source !== window || event.origin !== location.origin) return;
    const m = event.data;
    if (m?.type !== "mcp-notification" || !m.params) return;
    const p = m.params,
      host = m.hostId || "local";
    if (m.method === "account/rateLimits/updated") {
      const windows = [];
      for (const w of [p.rateLimits?.primary, p.rateLimits?.secondary]) {
        if (!Number.isFinite(w?.usedPercent) || w.usedPercent < 0) continue;
        windows.push({
          left: Math.max(0, 100 - w.usedPercent),
          minutes: numeric(w.windowDurationMins),
          reset: numeric(w.resetsAt),
        });
      }
      if (windows.length) remember(limits, host, windows);
      sample();
      return;
    }
    if (
      ![
        "thread/tokenUsage/updated",
        "turn/started",
        "turn/completed",
        "item/started",
        "item/completed",
        "item/fileChange/patchUpdated",
      ].includes(m.method) ||
      typeof p.threadId !== "string"
    )
      return;
    const key = splitKey(host, p.threadId);
    if (key === activeKey && (m.method === "item/started" || m.method === "turn/started" || m.method === "turn/completed")) resetSpeed();
    const turn = p.turnId || p.turn?.id;
    if (typeof turn === "string") remember(turns, turn, key);
    const entry = samples.get(key) || {};
    if (m.method === "item/fileChange/patchUpdated") {
      if (entry.turn && turn && turn !== entry.turn) return;
      if (!Array.isArray(p.changes)) return;
      entry.files ||= [];
      updateItem(entry, { type: "fileChange", changes: p.changes, id: p.itemId }, true);
    } else if (m.method === "item/started" || m.method === "item/completed") {
      if (!["fileChange", "commandExecution", "webSearch", "imageGeneration"].includes(p.item?.type))
        return;
      if (entry.turn && turn && turn !== entry.turn) return;
      entry.files ||= [];
      updateItem(entry, p.item, m.method === "item/started");
    } else if (m.method === "thread/tokenUsage/updated") {
      const report = p.tokenUsage;
      if (!report?.total) return;
      if (entry.turn && turn && entry.turn !== turn) return;
      const { total, last } = report;
      entry.input = numeric(total.inputTokens);
      entry.output = numeric(total.outputTokens);
      const cached = numeric(total.cachedInputTokens);
      entry.cached = valid(entry.input) && valid(cached) && cached <= entry.input ? cached : null;
      entry.total =
        numeric(total.totalTokens) ??
        (valid(entry.input) && valid(entry.output) ? entry.input + entry.output : null);
      entry.used =
        numeric(last?.totalTokens) ??
        (valid(last?.inputTokens) && valid(last?.outputTokens)
          ? last.inputTokens + last.outputTokens
          : null);
      entry.capacity = numeric(report.modelContextWindow);
    } else {
      entry.operation = null;
      if (m.method === "turn/started") {
        entry.files = [];
      }
      entry.turn = turn;
      entry.status = m.method === "turn/started" ? "active" : p.turn?.status;
    }
    remember(samples, key, entry);
    sample();
  }
  function activity(slot, kind) {
    // The strings here describe the *observed* operation, never the contents of a step.
    if (/^(?:analyzing request|正在分析请求)/i.test(slot)) return ["scan", "分析请求"];
    if (
      /^(?:web_?search|browser_search)$/i.test(kind) ||
      /^(?:searching (?:the )?web|searching online|web search|browsing the web|正在(?:联网|上网|搜索(?:网页|网络|互联网)|浏览网页)|联网搜索|搜索网页|浏览网页|网络搜索)/i.test(
        slot,
      )
    )
      return ["web", "联网搜索"];
    const refs = slot.match(
      /^(?:reading|正在阅读|正在读取)\s*(\d{1,4})\s*(?:sources?|个?(?:来源|网页|资料))/i,
    );
    if (refs) return ["web", "阅读 " + refs[1] + " 个来源"];
    if (
      /^image[_-]?gen/i.test(kind) ||
      /^(?:generating (?:an? )?image|creating (?:an? )?image|(?:正在)?(?:生成|绘制|创建)(?:一张)?(?:图像|图片|插图))/i.test(
        slot,
      )
    )
      return ["image", "生成图片"];
    if (/^(?:editing (?:an? )?image|(?:正在)?编辑(?:图像|图片))/i.test(slot))
      return ["image", "编辑图片"];
    if (/^(?:running|executing|(?:正在)?(?:运行|执行))\s*python/i.test(slot))
      return ["code", "执行 Python"];
    if (
      /^(?:test|testing|running tests|verifying|正在(?:测试|验证)|验证结果)/i.test(slot) ||
      kind === "test"
    )
      return ["code", "测试或验证"];
    if (
      /^(?:read_file|list_dir|file|open_file|document|files|upload|download)$/.test(kind) ||
      /(?:reading|opening|processing|uploading|downloading|listing).*(?:file|folder|directory|document|\.\w{1,6}\b)|(?:读取|打开|处理|上传|下载|列出|浏览).*(?:文件|文档|目录|表格|附件)/i.test(
        slot,
      )
    )
      return ["files", "处理文件"];
    if (
      /^(?:apply_patch|write|edit|coding)$/.test(kind) ||
      /^(?:writing|editing|coding|patching|正在(?:编辑|修改|编写|写入)|编辑文件)/i.test(slot)
    )
      return ["code", "编辑代码或文件"];
    if (
      /^(?:shell|command|exec_command|terminal)$/.test(kind) ||
      /^(?:running|executing|正在(?:运行|执行)|运行命令)/i.test(slot)
    )
      return ["code", "运行命令"];
    if (/^(?:searching|正在搜索)/i.test(slot)) return ["scan", "搜索中"];
    return ["scan", "正在处理"];
  }

  function currentFiles(page, entry) {
    if (entry.files?.length) return entry.files;
    // A client may only expose file chips in the transcript (no typed actions).
    // These are references, not evidence that a command read or edited them.
    const nodes = page.querySelectorAll(
      "[data-turn-transcript] [data-file-reference][data-prompt-link-href]",
    );
    const references = [];
    for (const node of [...nodes].slice(-12)) {
      if (!visible(node)) continue;
      const path = node.dataset.promptLinkHref;
      if (/^(?:[a-z]:[\\/]|\.{0,2}\/)/i.test(path)) recordFile(references, path, "引用");
    }
    return references;
  }

  // Keep only numeric samples from one visible assistant message at a time.
  let stream = null;
  let history = [];
  let speed = null;
  let lastLength = 0;

  function resetSpeed() {
    stream = null;
    history = [];
    speed = null;
    lastLength = 0;
  }

  function measureOutput(transcript, busy) {
    const response = busy && !document.hidden && transcript
      ? transcript.querySelectorAll("[data-response-update-host]:not([data-completed-response-item])")
      : null;
    const host = response?.[response.length - 1];
    const body = host?.querySelector("[data-markdown-text-style]") || host;
    if (!body || !visible(body)) {
      resetSpeed();
      return null;
    }
    const now = performance.now();
    const text = body.textContent;
    const tail = history[history.length - 1];
    if (stream !== host || text.length < lastLength || (tail && now - tail.time > 900)) {
      resetSpeed();
      stream = host;
      lastLength = text.length;
      history.push({ time: now, tokens: 0 });
      return null;
    }
    if (lastLength === text.length) return speed;

    // Approximate token density for Latin text, digits and CJK. Never count
    // the initial batch: its delivery interval is unknown.
    const added = text.slice(lastLength);
    lastLength = text.length;
    const ascii = added.match(/[\x00-\x7f]/g)?.length || 0;
    const tokens = ascii / 4 + (added.length - ascii) * 0.8;
    history.push({ time: now, tokens: tail.tokens + tokens });
    while (history.length > 2 && now - history[0].time > 3000) history.shift();
    const seconds = (now - history[0].time) / 1000;
    if (seconds >= 0.45) speed = (history[history.length - 1].tokens - history[0].tokens) / seconds;
    return speed;
  }

  function sample() {
    const page =
      one(document, '[data-app-shell-active-page="true"]') ||
      one(document, "[data-app-shell-main-surface]") ||
      document;
    const composer =
      one(page, "[data-composer-surface-variant]") ||
      one(document, "[data-composer-surface-variant]") ||
      page;
    const row = one(document, selected);
    const host = row?.dataset.appActionSidebarThreadHostId || "local";
    const transcript = last(page, "[data-turn-transcript]");
    const id =
      page.querySelector("[data-above-composer-conversation-id]")?.dataset.aboveComposerConversationId ||
      row?.dataset.appActionSidebarThreadId;
    const turn =
      transcript?.closest("[data-turn-key]")?.dataset.turnKey ||
      transcript?.dataset.turnId ||
      last(page, "[data-content-search-turn-key]")?.dataset.contentSearchTurnKey;
    const key = id ? splitKey(host, id) : turns.get(turn) || "";
    const entry = samples.get(key) || {};
    const picker =
      one(composer, "[data-selected-reasoning-effort]") ||
      one(composer, '[data-composer-navigation-target="reasoning"]') ||
      one(composer, "[data-composer-model-picker]");
    const model = one(composer, "[data-model-selection-label]") || picker;
    const name = [
      model?.dataset.modelSelectionLabel,
      model?.textContent?.slice(0, 55),
      short(model),
      short(picker),
    ].join(" ");
    const scene =
      Object.keys(planes).find((n) => new RegExp("(?:^|[^a-z])" + n + "(?:[^a-z]|$)", "i").test(name)) ||
      "";
    let effort =
      picker?.dataset.selectedReasoningEffort ||
      one(composer, "[data-reasoning-effort]")?.dataset.reasoningEffort ||
      "";
    if (!/^(?:none|minimal|low|medium|high|xhigh|max|extra_high|ultra|persistent)$/i.test(effort))
      effort = "";
    const mode = one(page, "[data-composer-mode-tag]");
    const controls =
      one(composer, "[data-fast-mode-enabled],[data-fast-mode],[data-service-tier]") ||
      one(
        document,
        '[data-model-picker-view] [data-fast-mode-enabled],[role="menu"] [data-fast-mode-enabled]',
      );
    const tier = model?.matches("[data-model-selection-label]")
      ? model.querySelector(".tabular-nums")
      : null;
    if (lastMode !== key + name) {
      observedFast = false;
      lastMode = key + name;
    }
    // In 26.1215 the service-tier glyph is the only icon inside this label.
    if (controls)
      observedFast =
        controls.dataset.fastModeEnabled === "true" ||
        controls.dataset.fastMode === "true" ||
        ["fast", "ultrafast"].includes(controls.dataset.serviceTier);
    else if (tier) observedFast = !!tier.querySelector(":scope > svg");
    const fast =
      observedFast ||
      !!one(
        composer,
        '[aria-pressed="true"][aria-label*="Fast" i],[aria-checked="true"][aria-label*="快速"]',
      ) ||
      /\bfast\b|快速模式/i.test(name);
    const persistent =
      effort === "persistent" ||
      /\bpersistent\b|持久|持续模式|长期运行/i.test(short(mode) + " " + name) ||
      !!one(
        composer,
        '[data-persistent="true"],[aria-pressed="true"][aria-label*="persistent" i],[aria-pressed="true"][aria-label*="持久"]',
      );
    const waiting = !!one(
      page,
      '[data-approval-pending="true"],[data-codex-approval-surface],[data-turn-status="waiting_for_approval"]',
    );
    const stop = one(
      composer,
      '[data-stop-response],button:is([aria-label="Stop" i],[aria-label^="Stop generating" i],[aria-label^="Stop response" i],[aria-label^="Interrupt" i],[aria-label^="停止"],[aria-label^="中断"])',
    );
    const current = transcript || page;
    const slot =
      last(current, '[data-activity-text-slot]:not([data-preview="true"])') ||
      one(composer, "[data-activity-text-slot]") ||
      last(
        page,
        "[data-turn-summary-slot] [data-activity-text-slot], [data-in-progress-fixed-content] [data-activity-text-slot]",
      );
    const allowed =
      slot &&
      !slot.closest(
        '[data-markdown-text-style],[data-conversation-role="user"],[data-user-message-bubble],[contenteditable=true]',
      );
    const caption = allowed
      ? summary(last(slot, "[data-activity-title]")?.textContent || slot.textContent)
      : "";
    const recent = entry.operation && Date.now() - entry.operation.at < 6500;
    const kind =
      last(current, "[data-tool-kind]")?.dataset.toolKind || (recent ? entry.operation.kind : "");
    const busy =
      !!stop ||
      waiting ||
      entry.status === "active" ||
      current.dataset?.turnStatus === "in_progress" ||
      !!one(current, '.typing-indicator[data-visible="true"]');
    const terminal = current.dataset?.turnStatus || entry.status;
    let task = ["idle", ""];
    if (waiting) task = ["wait", "等待确认"];
    else if (busy) task = activity(caption, kind);
    else if (terminal === "completed") task = ["idle", "任务已完成"];
    else if (["cancelled", "interrupted", "stopped"].includes(terminal)) task = ["idle", "已中断"];
    else if (terminal === "failed") task = ["idle", "任务失败"];
    const meter = one(
      composer,
      '[aria-label^="上下文用量"],[aria-label^="Context usage" i],[data-context-usage]',
    );
    const pct = short(meter).match(/(\d+(?:\.\d+)?)\s*%/);
    let context = null;
    if (pct && Number(pct[1]) <= 100)
      context = /left|remaining|剩余/i.test(short(meter)) ? 100 - Number(pct[1]) : Number(pct[1]);
    else if (valid(entry.used) && entry.capacity)
      context = Math.min(100, (100 * entry.used) / entry.capacity);
    const quota = (limits.get(host) || []).filter((w) => !w.reset || w.reset * 1000 > Date.now());
    const changed = activeKey !== key || (!key && lastTurn !== turn);
    if (changed) resetSpeed();
    const files = currentFiles(page, entry);
    const data = {
      files,
      scene,
      effort: effort.toLowerCase(),
      fast,
      persistent,
      task,
      context,
      quota,
      used: entry.used,
      capacity: entry.capacity,
      input: entry.input,
      output: entry.output,
      tps: measureOutput(transcript, busy && !waiting && !stale),
      cached: entry.cached,
      cacheHit: entry.input && valid(entry.cached) ? 100 * entry.cached / entry.input : null,
      total: entry.total,
    };
    // A reused composer can briefly retain the prior conversation's slot.
    const activityNode = slot || transcript || stop;
    if (changed && previous && activityNode === lastActivity && !entry.status) stale = task[1];
    if (lastActivity !== activityNode || stale !== task[1] || entry.status) stale = null;
    if (stale && !waiting) {
      data.task = ["idle", ""];
      data.files = [];
    }
    lastActivity = activityNode;
    const fingerprint = JSON.stringify(data);
    if (changed || previous !== fingerprint) {
      onChange(data, changed);
      activeKey = key;
      lastTurn = turn;
      previous = fingerprint;
    }
  }
  window.addEventListener("message", onReport, { signal });
  document.addEventListener("visibilitychange", sample, { signal });
  // React to an effort selection on the next DOM update, not the polling tick.
  const settingsObserver = new MutationObserver(() => {
    if (!document.hidden) sample();
  });
  settingsObserver.observe(document.body, {
    subtree: true,
    attributeFilter: [
      "data-selected-reasoning-effort",
      "data-reasoning-effort",
      "data-fast-mode-enabled",
      "data-persistent",
    ],
  });
  signal.addEventListener("abort", () => settingsObserver.disconnect(), { once: true });
  sample();
  interval = setInterval(() => {
    if (!document.hidden) sample();
  }, 180);
  signal.addEventListener("abort", () => clearInterval(interval), { once: true });
}
