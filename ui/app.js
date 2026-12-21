/* Support Agents Console — plain JS, no build step. */
(() => {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const ICON_BODIES = {
    route: '<circle cx="4.5" cy="10" r="2"/><circle cx="15.5" cy="5" r="2"/><circle cx="15.5" cy="15" r="2"/><path d="M6.5 10h3l4-5M9.5 10l4 5"/>',
    shield: '<path d="M10 2.5 16 5v4.5c0 3.6-2.4 6.4-6 8-3.6-1.6-6-4.4-6-8V5l6-2.5Z"/><path d="M10 7v3.6M10 13.2v.1"/>',
    record: '<rect x="3.5" y="4" width="13" height="12" rx="2"/><path d="M7 8h6M7 11.5h4"/>',
    trace: '<path d="M4 5.5h12M4 10h8M4 14.5h6"/><circle cx="15.5" cy="14.5" r="1.5"/>',
    error: '<circle cx="10" cy="10" r="7.5"/><path d="M10 6v4.6M10 13.7v.1"/>',
    message: '<path d="M4 4.5h12A1.5 1.5 0 0 1 17.5 6v6a1.5 1.5 0 0 1-1.5 1.5H9.2L5.5 16.8v-3.3H4A1.5 1.5 0 0 1 2.5 12V6A1.5 1.5 0 0 1 4 4.5Z"/>',
    tool: '<path d="M7.2 5.8 3.5 10l3.7 4.2M12.8 5.8 16.5 10l-3.7 4.2M11 4.8l-2 10.4"/>',
    tool_result: '<path d="M5.5 3.5h6.2l3.3 3.3V16a.5.5 0 0 1-.5.5h-9A.5.5 0 0 1 5 16V4a.5.5 0 0 1 .5-.5Z"/><path d="M11.5 3.5v3.8h3.5M8 10.5h4.5M8 13.3h3"/>',
    handoff: '<path d="M3 7h10.5M11 4l3 3-3 3M17 13H6.5M9 10l-3 3 3 3"/>',
    handoff_done: '<circle cx="10" cy="10" r="7"/><path d="m7 10 2.1 2.1L13 8.2"/>',
    guardrail: '<path d="M10 2.5 16 5v4.5c0 3.6-2.4 6.4-6 8-3.6-1.6-6-4.4-6-8V5l6-2.5Z"/><path d="M10 7v3.6M10 13.2v.1"/>',
    error_step: '<path d="M10 3.2 18 16.6H2L10 3.2Z"/><path d="M10 8v3.6M10 14.2v.1"/>',
  };

  const STEP_ICON_KEYS = {
    message: "message",
    tool: "tool",
    tool_result: "tool_result",
    handoff: "handoff",
    handoff_done: "handoff_done",
    guardrail: "guardrail",
    error: "error_step",
  };

  const KIND_LABELS = {
    message: "Message",
    tool: "Tool call",
    tool_result: "Tool result",
    handoff: "Handoff",
    handoff_done: "Handoff done",
    guardrail: "Guardrail",
    error: "Error",
  };

  const state = {
    meta: null,
    variant: "GUARDRAIL",
    caseId: null,
    turns: [],
    runCount: 0,
    turnSeq: 0,
    currentRunId: null,
    running: false,
    tab: "trace",
  };

  const dom = {};
  const tabOrder = ["trace", "answer", "raw"];
  const tabEls = {};
  const panelEls = {};
  let toastTimer = null;

  /* ---------- small helpers ---------- */

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined && text !== null) node.textContent = String(text);
    return node;
  }

  function makeSvg(inner, extraClass) {
    const svg = document.createElementNS(SVG_NS, "svg");
    svg.setAttribute("viewBox", "0 0 20 20");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("focusable", "false");
    svg.setAttribute("fill", "none");
    svg.setAttribute("stroke", "currentColor");
    svg.setAttribute("stroke-width", "1.7");
    svg.setAttribute("stroke-linecap", "round");
    svg.setAttribute("stroke-linejoin", "round");
    if (extraClass) svg.setAttribute("class", extraClass);
    svg.innerHTML = inner;
    return svg;
  }

  function padRun(n) {
    return String(n).padStart(3, "0");
  }

  function formatDuration(ms) {
    if (typeof ms !== "number" || !Number.isFinite(ms)) return "—";
    if (ms < 1000) return `${Math.max(0, Math.round(ms))} ms`;
    return `${(ms / 1000).toFixed(2)} s`;
  }

  function prefersReducedMotion() {
    return window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }

  function toast(message) {
    dom.toast.textContent = message;
    dom.toast.classList.add("show");
    window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(() => dom.toast.classList.remove("show"), 1800);
  }

  function emptyBox(title, text) {
    const box = el("div", "empty-inspector");
    box.append(el("strong", null, title), document.createTextNode(text));
    return box;
  }

  async function copyText(text, okLabel) {
    if (!text) {
      toast("Nothing to copy yet.");
      return;
    }
    const legacyCopy = () => {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.setAttribute("readonly", "");
      ta.style.cssText = "position:fixed;top:-1000px;left:-1000px;opacity:0";
      document.body.append(ta);
      ta.select();
      const ok = document.execCommand("copy");
      ta.remove();
      if (!ok) throw new Error("copy rejected");
    };
    try {
      if (navigator.clipboard && window.isSecureContext) {
        await navigator.clipboard.writeText(text);
        toast(okLabel);
      } else {
        legacyCopy();
        toast(okLabel);
      }
    } catch (error) {
      try {
        legacyCopy();
        toast(okLabel);
      } catch (fallbackError) {
        toast("Copy failed. Select the text and copy it manually.");
      }
    }
  }

  /* ---------- cached elements & bindings ---------- */

  function cacheDom() {
    const ids = [
      "endpoint-pill", "endpoint-text", "model-chip", "variant-list", "case-list", "case-count",
      "run-progress", "active-variant-label", "clear-btn", "thread", "thread-inner", "composer",
      "message", "composer-variant", "run-btn", "run-btn-label", "run-ref", "outcome-chip",
      "trace-summary", "trace-note", "trace-list", "panel-trace", "panel-answer", "panel-raw",
      "copy-answer", "copy-raw", "answer-full", "raw-json", "foot-model", "toast", "composer-error",
    ];
    ids.forEach((id) => { dom[id] = document.getElementById(id); });
    dom.composerBox = dom.composer.querySelector(".composer-box");
    dom.endpointDot = document.getElementById("endpoint-dot");
    dom.tabPanels = document.querySelector(".tab-panels");
    dom.answerLabel = document.querySelector("#panel-answer .panel-label");
    dom.rawLabel = document.querySelector("#panel-raw .panel-label");
    dom.variantList = dom["variant-list"];
    dom.caseList = dom["case-list"];
    dom.clearBtn = dom["clear-btn"];
    dom.copyAnswer = dom["copy-answer"];
    dom.copyRaw = dom["copy-raw"];
    dom.answerFull = dom["answer-full"];
    tabOrder.forEach((name) => {
      tabEls[name] = document.getElementById(`tab-${name}`);
      panelEls[name] = document.getElementById(`panel-${name}`);
    });
  }

  function bindEvents() {
    dom.composer.addEventListener("submit", onSubmit);
    dom.message.addEventListener("input", () => {
      autoGrow();
      syncCaseSelection();
      clearComposerError();
    });
    dom.message.addEventListener("keydown", (event) => {
      if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
        event.preventDefault();
        if (state.running) {
          showComposerError("A run is already in progress. Wait for it to finish.");
          return;
        }
        if (typeof dom.composer.requestSubmit === "function") dom.composer.requestSubmit();
        else onSubmit(new Event("submit", { cancelable: true }));
      }
    });

    dom.variantList.addEventListener("keydown", (event) => {
      const keys = ["ArrowDown", "ArrowRight", "ArrowUp", "ArrowLeft", "Home", "End"];
      if (!keys.includes(event.key)) return;
      const items = Array.from(dom.variantList.querySelectorAll(".variant-item"));
      const index = items.indexOf(document.activeElement);
      if (index < 0) return;
      event.preventDefault();
      let next = index;
      if (event.key === "ArrowDown" || event.key === "ArrowRight") next = (index + 1) % items.length;
      else if (event.key === "ArrowUp" || event.key === "ArrowLeft") next = (index - 1 + items.length) % items.length;
      else if (event.key === "Home") next = 0;
      else next = items.length - 1;
      selectVariant(items[next].dataset.variant);
      items[next].focus();
    });

    dom.caseList.addEventListener("keydown", (event) => {
      const keys = ["ArrowDown", "ArrowUp", "Home", "End"];
      if (!keys.includes(event.key)) return;
      const items = Array.from(dom.caseList.querySelectorAll(".case-item"));
      const index = items.indexOf(document.activeElement);
      if (index < 0 || !items.length) return;
      event.preventDefault();
      let next = index;
      if (event.key === "ArrowDown") next = (index + 1) % items.length;
      else if (event.key === "ArrowUp") next = (index - 1 + items.length) % items.length;
      else if (event.key === "Home") next = 0;
      else next = items.length - 1;
      selectCase(items[next].dataset.caseId);
      items[next].focus();
    });

    dom.clearBtn.addEventListener("click", clearThread);

    dom.tabs = document.querySelector('[role="tablist"]');
    tabOrder.forEach((name) => {
      tabEls[name].addEventListener("click", () => switchTab(name));
    });
    dom.tabs.addEventListener("keydown", (event) => {
      const keys = ["ArrowRight", "ArrowLeft", "Home", "End"];
      if (!keys.includes(event.key)) return;
      event.preventDefault();
      const focused = tabOrder.find((key) => tabEls[key] === document.activeElement);
      let index = tabOrder.indexOf(focused || state.tab);
      if (event.key === "ArrowRight") index = (index + 1) % tabOrder.length;
      else if (event.key === "ArrowLeft") index = (index - 1 + tabOrder.length) % tabOrder.length;
      else if (event.key === "Home") index = 0;
      else index = tabOrder.length - 1;
      switchTab(tabOrder[index], { focus: true });
    });

    dom.copyAnswer.addEventListener("click", () => copyText(currentTurn() ? currentTurn().answer : "", "Answer copied."));
    dom.copyRaw.addEventListener("click", () => {
      const turn = currentTurn();
      if (!turn) return;
      copyText(JSON.stringify(turn.raw, null, 2), "Run JSON copied.");
    });
  }

  /* ---------- metadata & sidebar ---------- */

  function setEndpointPill(tone, text, title) {
    dom["endpoint-pill"].className = tone ? `endpoint-pill ${tone}` : "endpoint-pill";
    dom["endpoint-text"].textContent = text;
    dom["endpoint-pill"].title = title || text;
  }

  function renderTopbar() {
    const model = (state.meta && state.meta.model) || {};
    dom["model-chip"].textContent = model.name || "model";
    dom["model-chip"].title = `Model: ${model.name || "unknown"}\nEndpoint: ${model.endpoint || "unknown"}`;
    dom["foot-model"].textContent = model.name || "—";
    const status = model.status || {};
    if (status.reachable === false) {
      setEndpointPill("warn", "Model endpoint unreachable", `${model.endpoint || "Configured endpoint"} is not accepting connections. Start it, then reload.`);
    } else if (model.key_configured === false) {
      setEndpointPill("warn", "API key missing", "Set MODEL_API_KEY in .env, then restart the console.");
    } else if (status.reachable) {
      setEndpointPill("ok", "Endpoint reachable", `${model.name} at ${model.endpoint} (${status.host}:${status.port})`);
    } else {
      setEndpointPill("", "Endpoint status unknown", model.endpoint || "");
    }
  }

  function renderVariants() {
    dom["variant-list"].replaceChildren();
    state.meta.variants.forEach((variant) => {
      const btn = el("button", "variant-item");
      btn.type = "button";
      btn.dataset.variant = variant.id;
      btn.setAttribute("role", "radio");
      btn.setAttribute("aria-checked", "false");
      btn.tabIndex = -1;

      const radio = el("span", "variant-radio");
      radio.setAttribute("aria-hidden", "true");
      const body = el("span", "variant-body");
      body.append(
        el("span", "variant-id", variant.id),
        el("span", "variant-summary", variant.summary || ""),
        el("span", "variant-kind", variant.kind || "variant"),
      );
      btn.append(radio, body);
      btn.addEventListener("click", () => selectVariant(variant.id));
      dom["variant-list"].append(btn);
    });
  }

  function selectVariant(id) {
    if (!state.meta || !state.meta.variants.some((v) => v.id === id)) return;
    state.variant = id;
    const items = Array.from(dom["variant-list"].querySelectorAll(".variant-item"));
    items.forEach((item) => {
      const active = item.dataset.variant === id;
      item.classList.toggle("selected", active);
      item.setAttribute("aria-checked", String(active));
      item.tabIndex = active ? 0 : -1;
    });
    const variant = state.meta.variants.find((v) => v.id === id);
    dom["active-variant-label"].textContent = variant ? `${variant.id} · ${variant.label}` : id;
    dom["composer-variant"].textContent = id;
  }

  function renderCases() {
    dom["case-list"].replaceChildren();
    state.meta.cases.forEach((item) => {
      const btn = el("button", "case-item");
      btn.type = "button";
      btn.dataset.caseId = item.id;
      btn.setAttribute("role", "option");
      btn.setAttribute("aria-selected", "false");
      btn.tabIndex = -1;

      const textWrap = el("span");
      textWrap.append(
        el("span", "case-cat", item.category || (item.expected_tool ? "general" : "sample case")),
        el("span", "case-text", item.input || ""),
      );
      btn.append(textWrap, el("span", "case-num", item.id));
      btn.addEventListener("click", () => selectCase(item.id));
      dom["case-list"].append(btn);
    });
    dom["case-count"].textContent = String(state.meta.cases.length);
  }

  function selectCase(id) {
    if (!state.meta) return;
    const item = state.meta.cases.find((c) => c.id === id);
    if (!item) return;
    state.caseId = id;
    dom.message.value = item.input || "";
    autoGrow();
    clearComposerError();
    updateCaseSelectionUI();
  }

  function clearCaseSelection() {
    state.caseId = null;
    updateCaseSelectionUI();
  }

  function syncCaseSelection() {
    if (!state.meta || !state.caseId) return;
    const item = state.meta.cases.find((c) => c.id === state.caseId);
    if (!item || dom.message.value.trim() !== (item.input || "").trim()) clearCaseSelection();
  }

  function updateCaseSelectionUI() {
    const items = Array.from(dom["case-list"].querySelectorAll(".case-item"));
    let hasSelected = false;
    items.forEach((item) => {
      const active = item.dataset.caseId === state.caseId;
      if (active) hasSelected = true;
      item.classList.toggle("selected", active);
      item.setAttribute("aria-selected", String(active));
    });
    const rovingId = hasSelected ? state.caseId : (items[0] && items[0].dataset.caseId);
    items.forEach((item) => { item.tabIndex = item.dataset.caseId === rovingId ? 0 : -1; });
  }

  /* ---------- thread ---------- */

  function autoGrow() {
    const ta = dom.message;
    ta.style.height = "auto";
    ta.style.height = `${Math.min(ta.scrollHeight, 170)}px`;
  }

  function showComposerError(message) {
    dom["composer-error"].textContent = message || "";
    dom["composer-error"].hidden = !message;
    dom.composerBox.classList.toggle("invalid", Boolean(message));
    dom.message.setAttribute("aria-invalid", message ? "true" : "false");
  }

  function clearComposerError() {
    showComposerError("");
  }

  function removeEmptyState() {
    const empty = dom["thread-inner"].querySelector(".empty-state");
    if (empty) empty.remove();
  }

  function renderEmptyState() {
    dom["thread-inner"].replaceChildren();
    const box = el("div", "empty-state");
    const icon = el("div", "empty-icon");
    icon.append(makeSvg(ICON_BODIES.route));
    box.append(icon);
    box.append(el("h2", null, "Run a message. Read the route."));
    box.append(el("p", null, "Pick a variant on the left, load a sample case or type your own question, then run it. The answer and the routing trace stay side by side."));

    const chips = el("div", "empty-chips");
    const picks = [];
    const guardrailCase = state.meta.cases.find((c) => c.id === "01");
    const cancelCase = state.meta.cases.find((c) => c.category === "order_cancellation");
    const payCase = state.meta.cases.find((c) => c.expected_tool === "check_payment_methods");
    [guardrailCase, cancelCase, payCase].forEach((item) => {
      if (item && !picks.some((p) => p.id === item.id)) picks.push(item);
    });
    picks.forEach((item) => {
      const chip = el("button", "empty-chip", item.category ? item.category.replace(/_/g, " ") : "sample case");
      chip.type = "button";
      chip.addEventListener("click", () => selectCase(item.id));
      chips.append(chip);
    });
    if (state.meta.recorded) {
      const recChip = el("button", "empty-chip", "Show recorded run");
      recChip.type = "button";
      recChip.addEventListener("click", showRecordedRun);
      chips.append(recChip);
    }
    box.append(chips);
    box.append(el("p", "empty-note", "Live runs call the model configured in .env. A recorded run is loaded from evals/data/agent_model_answer.jsonl and labelled."));
    dom["thread-inner"].append(box);
  }

  function showThreadError(title, text, retryLabel, onRetry) {
    removeThreadError();
    const banner = el("div", "thread-error");
    banner.setAttribute("role", "alert");
    const copy = el("div");
    copy.append(el("strong", null, title), document.createElement("br"), document.createTextNode(text));
    const btn = el("button", "btn small", retryLabel);
    btn.type = "button";
    btn.addEventListener("click", onRetry);
    banner.append(copy, btn);
    dom.thread.insertBefore(banner, dom["thread-inner"]);
  }

  function removeThreadError() {
    const banner = dom.thread.querySelector(".thread-error");
    if (banner) banner.remove();
  }

  function scrollThread() {
    dom.thread.scrollTop = dom.thread.scrollHeight;
  }

  function currentTurn() {
    return state.turns.find((t) => t.id === state.currentRunId) || null;
  }

  function outcomeFor(turn) {
    switch (turn.status) {
      case "completed": return { tone: "ok", label: "Answered", inspector: "Completed" };
      case "tripped": return { tone: "warn", label: "Guardrail tripped", inspector: "Tripped" };
      case "recorded": return { tone: "neutral", label: "Recorded", inspector: "Recorded" };
      case "error": return { tone: "danger", label: "Run failed", inspector: "Failed" };
      default: return { tone: "neutral", label: "Running", inspector: "Running" };
    }
  }

  function createTurnElement(turn) {
    const article = el("article", "turn");
    article.dataset.turnId = turn.id;

    const meta = el("div", "turn-meta");
    meta.append(el("span", "run-no", turn.recorded ? "Recorded sample" : `Run ${padRun(turn.runNo)}`));
    meta.append(el("span", "variant-chip", turn.recorded ? "RECORDED" : turn.variant));
    const tag = el("span", "outcome-tag neutral", "Running");
    const time = el("span", "turn-time", "running");
    time.setAttribute("aria-hidden", "true");
    meta.append(tag, time);
    article.append(meta);

    const user = el("div", "bubble user");
    user.append(el("span", "bubble-label", "Customer message"), document.createTextNode(turn.message));
    article.append(user);

    const assistant = el("div", "bubble assistant running");
    assistant.setAttribute("aria-label", "Run in progress");
    article.append(assistant);

    turn.el = article;
    turn.assistantEl = assistant;
    turn.tagEl = tag;
    turn.timeEl = time;
    return article;
  }

  function updateTurnMeta(turn) {
    if (!turn.tagEl) return;
    const outcome = outcomeFor(turn);
    turn.tagEl.className = `outcome-tag ${outcome.tone}`;
    turn.tagEl.textContent = outcome.label;
    let timeText = "running";
    if (turn.status === "recorded") timeText = "recorded";
    else if (turn.status === "error") timeText = "failed";
    else if (turn.status !== "running") timeText = formatDuration(turn.duration_ms);
    turn.timeEl.textContent = timeText;
  }

  function finalAgentName(turn) {
    if (turn.status === "tripped") return "Guardrail";
    if (turn.recorded) return "Recorded run";
    const steps = turn.steps || [];
    for (let i = steps.length - 1; i >= 0; i -= 1) {
      if (steps[i].kind === "message" && steps[i].agent) return steps[i].agent;
    }
    return "Support agent";
  }

  function renderAssistantBubble(turn) {
    const bubble = turn.assistantEl;
    if (!bubble) return;
    bubble.className = "bubble assistant";
    bubble.removeAttribute("aria-label");
    bubble.replaceChildren();

    if (turn.status === "running") {
      bubble.classList.add("running");
      bubble.setAttribute("aria-label", "Run in progress");
      const spinner = el("span", "spinner");
      spinner.setAttribute("aria-hidden", "true");
      const lines = el("div", "skeleton-lines");
      lines.setAttribute("aria-hidden", "true");
      lines.append(el("span"), el("span"));
      bubble.append(spinner, lines);
      return;
    }

    if (turn.status === "error") {
      bubble.classList.add("error");
      const head = el("div", "error-head");
      head.append(makeSvg(ICON_BODIES.error, "error-icon"));
      const copy = el("div");
      copy.append(
        el("div", "error-title", "Run failed"),
        el("p", "error-text", turn.error || "The run failed before an answer was returned."),
      );
      head.append(copy);
      bubble.append(head);
      if (turn.detail) bubble.append(el("pre", "error-detail", turn.detail));
      const actions = el("div", "error-actions");
      const retry = el("button", "btn small", "Retry");
      retry.type = "button";
      retry.addEventListener("click", () => {
        if (state.running) return;
        runTurn({ variant: turn.variant, message: turn.message });
      });
      const inspect = el("button", "btn ghost small", "Inspect raw");
      inspect.type = "button";
      inspect.addEventListener("click", () => {
        switchTab("raw");
        if (window.matchMedia("(max-width: 1220px)").matches) {
          dom.answerFull.closest(".inspector").scrollIntoView({ behavior: prefersReducedMotion() ? "auto" : "smooth", block: "start" });
        }
      });
      actions.append(retry, inspect);
      bubble.append(actions);
      return;
    }

    if (turn.recorded) bubble.classList.add("recorded");
    if (turn.status === "tripped") bubble.classList.add("tripped");

    const head = el("div", "bubble-head");
    const badge = el("span", "agent-badge");
    badge.append(makeSvg(turn.status === "tripped" ? ICON_BODIES.shield : turn.recorded ? ICON_BODIES.record : ICON_BODIES.route));
    badge.append(el("span", null, finalAgentName(turn)));
    head.append(badge, el("span", "answer-label", turn.status === "tripped" ? "Guardrail verdict" : turn.recorded ? "Recorded answer" : "Final answer"));
    bubble.append(head);

    if (turn.recorded) {
      bubble.append(el("div", "recorded-note", "Recorded run from evals/data/agent_model_answer.jsonl — not a live call."));
    }
    if (turn.status === "tripped") {
      bubble.append(el("div", "recorded-note", "Stopped at the input guardrail before routing. No specialist agent or tool was called."));
    }

    bubble.append(el("p", "answer-text", turn.answer || "(no answer text returned)"));

    const foot = el("div", "bubble-foot");
    const tc = turn.toolcall && turn.toolcall !== "none" ? `toolcall · ${turn.toolcall}` : "toolcall · none";
    foot.append(el("span", "toolcall-chip", tc));
    const traceBtn = el("button", "link-btn");
    traceBtn.type = "button";
    traceBtn.append(document.createTextNode("View trace"), makeSvg(ICON_BODIES.trace));
    traceBtn.addEventListener("click", () => {
      switchTab("trace");
      dom.tabPanels.scrollTop = 0;
      if (window.matchMedia("(max-width: 1220px)").matches) {
        document.querySelector(".inspector").scrollIntoView({ behavior: prefersReducedMotion() ? "auto" : "smooth", block: "start" });
      }
    });
    foot.append(traceBtn);
    bubble.append(foot);
  }

  /* ---------- running a live turn ---------- */

  function onSubmit(event) {
    event.preventDefault();
    if (state.running) {
      showComposerError("A run is already in progress. Wait for it to finish.");
      return;
    }
    const message = dom.message.value.trim();
    if (!message) {
      showComposerError("Enter a message or pick a sample case before running.");
      dom.message.focus();
      return;
    }
    if (!state.meta) {
      showComposerError("The console is not connected to its local server. Retry once it is reachable.");
      return;
    }
    clearComposerError();
    const variant = state.variant;
    runTurn({ variant, message });
  }

  function setRunningUI(running, turn) {
    dom["run-progress"].hidden = !running;
    dom.thread.setAttribute("aria-busy", String(running));
    dom["run-btn"].disabled = running || !state.meta;
    dom["run-btn-label"].textContent = running ? "Running…" : "Run agent";
    dom["clear-btn"].disabled = running;
    dom["clear-btn"].hidden = state.turns.length === 0;
    if (running && turn) showRunningInspector(turn);
  }

  async function runTurn({ variant, message }) {
    if (state.running) return;
    const turn = {
      id: `t${++state.turnSeq}`,
      runNo: ++state.runCount,
      variant,
      message,
      status: "running",
      timeLabel: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      answer: "",
      steps: [],
      toolcall: "none",
      duration_ms: null,
      raw: null,
    };
    state.turns.push(turn);
    state.currentRunId = turn.id;
    state.running = true;
    removeEmptyState();
    removeThreadError();
    dom["thread-inner"].append(createTurnElement(turn));
    renderAssistantBubble(turn);
    updateTurnMeta(turn);
    setRunningUI(true, turn);
    scrollThread();

    let data = null;
    try {
      const response = await fetch("/api/run", {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({ variant, message }),
      });
      try {
        data = await response.json();
      } catch (parseError) {
        data = null;
      }
      if (!data || typeof data !== "object") {
        data = {
          ok: false,
          outcome: "error",
          variant,
          input: message,
          error: `The console server returned HTTP ${response.status} without a readable result.`,
          detail: "Non-JSON response from /api/run.",
        };
      } else if (!response.ok && data.ok !== false) {
        data = { ...data, ok: false, outcome: "error", error: data.error || `The console server returned HTTP ${response.status}.` };
      }
    } catch (networkError) {
      data = {
        ok: false,
        outcome: "error",
        variant,
        input: message,
        error: "Could not reach the console server. Check the terminal running scripts/console_server.py, then retry.",
        detail: String((networkError && networkError.message) || networkError),
      };
    }

    const ok = data.ok === true;
    if (!ok) {
      turn.status = "error";
      turn.error = data.error || "The run failed before an answer was returned.";
      turn.detail = data.detail ? String(data.detail) : "";
      turn.raw = data;
    } else {
      turn.status = data.outcome === "tripped" ? "tripped" : "completed";
      turn.answer = typeof data.answer === "string" ? data.answer : "";
      turn.steps = Array.isArray(data.steps) ? data.steps : [];
      turn.toolcall = data.toolcall ? String(data.toolcall) : "none";
      turn.duration_ms = typeof data.duration_ms === "number" ? data.duration_ms : null;
      turn.raw = data;
    }

    state.running = false;
    renderAssistantBubble(turn);
    updateTurnMeta(turn);
    setRunningUI(false, turn);
    if (state.currentRunId === turn.id) renderInspector(turn);
    updateClearButton();
    scrollThread();
  }

  function updateClearButton() {
    dom["clear-btn"].hidden = state.turns.length === 0;
    dom["clear-btn"].disabled = state.running;
  }

  function clearThread() {
    if (state.running) return;
    state.turns = [];
    state.currentRunId = null;
    dom["thread-inner"].replaceChildren();
    renderEmptyState();
    setInspectorEmpty();
    updateClearButton();
    toast("Thread cleared.");
  }

  function showRecordedRun() {
    const rec = state.meta && state.meta.recorded;
    if (!rec || state.running) return;
    const steps = Array.isArray(rec.steps) ? rec.steps : [];
    const turn = {
      id: `t${++state.turnSeq}`,
      runNo: null,
      recorded: true,
      variant: "RECORDED",
      message: rec.input || "",
      status: "recorded",
      answer: rec.answer || "",
      steps,
      toolcall: rec.toolcall || "none",
      duration_ms: null,
      raw: {
        recorded: true,
        source: rec.source || "evals/data/agent_model_answer.jsonl",
        input: rec.input || "",
        model_answer: rec.answer || "",
        model_toolcall: rec.toolcall || "none",
        expected_tool: rec.expected_tool || null,
        expected_category: rec.expected_category || null,
      },
    };
    state.turns.push(turn);
    state.currentRunId = turn.id;
    removeEmptyState();
    removeThreadError();
    const node = createTurnElement(turn);
    dom["thread-inner"].append(node);
    renderAssistantBubble(turn);
    updateTurnMeta(turn);
    renderInspector(turn);
    updateClearButton();
    dom.tabPanels.scrollTop = 0;
    scrollThread();
  }

  /* ---------- inspector ---------- */

  function switchTab(name, options = {}) {
    if (!tabOrder.includes(name)) return;
    state.tab = name;
    tabOrder.forEach((key) => {
      const active = key === name;
      tabEls[key].setAttribute("aria-selected", String(active));
      tabEls[key].tabIndex = active ? 0 : -1;
      panelEls[key].hidden = !active;
    });
    if (options.focus) tabEls[name].focus();
  }

  function setInspectorEmpty() {
    dom["run-ref"].textContent = "No run yet";
    dom["outcome-chip"].hidden = true;
    dom["trace-summary"].replaceChildren();
    dom["trace-note"].hidden = true;
    dom["trace-list"].replaceChildren(emptyBox("No run yet.", "Run the agent to see its trace, answer, and raw JSON here."));
    dom["answer-full"].replaceChildren(emptyBox("No answer yet.", "The returned answer will appear here after a run."));
    dom["raw-json"].textContent = "{}";
    dom["raw-json"].classList.add("is-empty");
    dom["copy-answer"].disabled = true;
    dom["copy-raw"].disabled = true;
    dom.answerLabel.textContent = "Final answer";
    dom.rawLabel.textContent = "Run JSON";
  }

  function showRunningInspector(turn) {
    dom["run-ref"].textContent = `Run ${padRun(turn.runNo)} · ${turn.variant}`;
    dom["outcome-chip"].hidden = true;
    dom["trace-summary"].replaceChildren();
    dom["trace-note"].hidden = true;
    dom["trace-list"].replaceChildren(emptyBox("Running…", "Waiting for the agent to finish. The trace appears when the run returns."));
    dom["answer-full"].replaceChildren(emptyBox("Running…", "The answer appears here when the run returns."));
    dom["raw-json"].textContent = "{}";
    dom["raw-json"].classList.add("is-empty");
    dom["copy-answer"].disabled = true;
    dom["copy-raw"].disabled = true;
    dom.answerLabel.textContent = "Final answer";
    dom.rawLabel.textContent = "Run JSON";
    dom.tabPanels.scrollTop = 0;
  }

  function createStat(label, value) {
    const stat = el("div", "stat");
    stat.append(el("span", "stat-label", label), el("span", "stat-value", value));
    return stat;
  }

  function createStepNode(step) {
    const kind = String(step.kind || "step");
    const li = el("li", `step kind-${kind}`);
    const icon = el("span", "step-icon");
    icon.append(makeSvg(ICON_BODIES[STEP_ICON_KEYS[kind]] || ICON_BODIES.tool));
    const body = el("div", "step-body");
    const top = el("div", "step-top");
    const name = step.name || step.agent || "Step";
    top.append(
      el("span", "step-name", name),
      el("span", "step-kind", KIND_LABELS[kind] || kind.replace(/_/g, " ").toUpperCase()),
    );
    body.append(top);
    if (step.detail) body.append(el("span", "step-detail", step.detail));
    li.append(icon, body);
    return li;
  }

  function renderInspector(turn) {
    const outcome = outcomeFor(turn);
    dom["run-ref"].textContent = turn.recorded
      ? "Recorded sample"
      : `Run ${padRun(turn.runNo)} · ${turn.variant}`;
    dom["outcome-chip"].className = `outcome-chip ${outcome.tone}`;
    dom["outcome-chip"].textContent = outcome.inspector;
    dom["outcome-chip"].hidden = false;

    const steps = turn.status === "error"
      ? [{ kind: "error", name: "Run failed", detail: [turn.error, turn.detail].filter(Boolean).join("\n") }]
      : (turn.steps || []);
    const toolCount = steps.filter((s) => s.kind === "tool").length;
    const handoffCount = steps.filter((s) => s.kind === "handoff").length;
    const duration = turn.status === "error" || turn.recorded ? "—" : formatDuration(turn.duration_ms);

    dom["trace-summary"].replaceChildren(
      createStat("Steps", String(steps.length)),
      createStat("Tools", String(toolCount)),
      createStat("Handoffs", String(handoffCount)),
      createStat("Duration", duration),
    );

    let note = "";
    if (turn.recorded) {
      note = `Recorded run from ${turn.raw.source}. Trace steps are reconstructed from the recorded model_toolcall string, not captured live.`;
    } else if (turn.status === "error") {
      note = "The run failed before a usable answer was returned. The error detail is kept below and in Raw.";
    }
    dom["trace-note"].textContent = note;
    dom["trace-note"].hidden = !note;

    if (!steps.length) {
      dom["trace-list"].replaceChildren(emptyBox("No trace steps.", "The run returned without trace items."));
    } else {
      dom["trace-list"].replaceChildren(...steps.map(createStepNode));
    }

    dom.answerLabel.textContent = turn.recorded ? "Recorded answer" : "Final answer";
    dom.rawLabel.textContent = turn.recorded ? "Recorded JSON" : "Run JSON";
    if (turn.recorded) {
      const noteEl = el("div", "empty-inspector", "");
      noteEl.style.marginBottom = "9px";
      noteEl.style.textAlign = "left";
      noteEl.style.padding = "9px 11px";
      noteEl.textContent = "Loaded from evals/data/agent_model_answer.jsonl. Not a live run.";
      dom["answer-full"].replaceChildren(noteEl, document.createTextNode(turn.answer || "—"));
    } else {
      dom["answer-full"].textContent = turn.answer || "—";
    }

    dom["raw-json"].textContent = JSON.stringify(turn.raw, null, 2);
    dom["raw-json"].classList.remove("is-empty");
    dom["copy-answer"].disabled = false;
    dom["copy-raw"].disabled = false;
    dom.tabPanels.scrollTop = 0;
  }

  /* ---------- metadata load & boot ---------- */

  async function loadMeta() {
    state.meta = null;
    state.caseId = null;
    dom["run-btn"].disabled = true;
    dom["clear-btn"].hidden = true;
    setEndpointPill("", "Checking endpoint…", "Checking the local console and model endpoint");
    removeThreadError();
    removeEmptyState();
    dom["thread-inner"].append(emptyBox("Loading console…", "Reading sample cases and model settings from the local server."));
    try {
      const response = await fetch("/api/meta", { headers: { Accept: "application/json" }, cache: "no-store" });
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const meta = await response.json();
      if (!meta || !Array.isArray(meta.variants) || !Array.isArray(meta.cases)) {
        throw new Error("Unexpected metadata response.");
      }
      state.meta = meta;
      renderTopbar();
      renderVariants();
      const preferred = meta.variants.some((v) => v.id === "GUARDRAIL") ? "GUARDRAIL" : meta.variants[0].id;
      selectVariant(preferred);
      renderCases();
      const firstCase = meta.cases.find((c) => c.id === "01") || meta.cases[0];
      if (firstCase) selectCase(firstCase.id);
      updateCaseSelectionUI();
      dom["thread-inner"].replaceChildren();
      renderEmptyState();
      setInspectorEmpty();
      updateClearButton();
      dom["run-btn"].disabled = false;
      dom["run-btn-label"].textContent = "Run agent";
      dom["foot-model"].textContent = (meta.model && meta.model.name) || "—";
      if (meta.model && meta.model.status && meta.model.status.reachable === false) {
        toast("Model endpoint is not reachable. Live runs may fail until it is started.");
      }
    } catch (error) {
      state.meta = null;
      dom["thread-inner"].replaceChildren();
      setEndpointPill("danger", "Console server unreachable", "Could not load /api/meta from the local server.");
      dom["model-chip"].textContent = "—";
      dom["active-variant-label"].textContent = "—";
      dom["composer-variant"].textContent = "—";
      dom["variant-list"].replaceChildren();
      dom["case-list"].replaceChildren();
      dom["case-count"].textContent = "—";
      dom["run-btn"].disabled = true;
      showThreadError(
        "Could not load the console.",
        "The local server did not answer /api/meta. Check the terminal running scripts/console_server.py, then retry.",
        "Retry",
        loadMeta,
      );
      setInspectorEmpty();
    }
  }

  function init() {
    cacheDom();
    bindEvents();
    setInspectorEmpty();
    switchTab("trace");
    updateCaseSelectionUI();
    autoGrow();
    loadMeta();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
