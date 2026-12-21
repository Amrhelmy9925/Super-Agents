---
name: Support Agents Console
description: Local developer console for running and inspecting Support Agents routing variants.
colors:
  canvas: "#f4f5f7"
  surface: "#ffffff"
  surface-muted: "#f9fafb"
  surface-subtle: "#f1f3f6"
  border: "#e3e6eb"
  border-strong: "#cdd3dc"
  text: "#12161d"
  text-secondary: "#39424f"
  text-muted: "#5e6878"
  text-faint: "#64748b"
  accent: "#2563eb"
  accent-hover: "#1d4ed8"
  accent-soft: "#eef4ff"
  accent-border: "#bfd4ff"
  success: "#157f3c"
  success-soft: "#e8f5ed"
  success-border: "#b9e0c8"
  warning: "#8a5300"
  warning-soft: "#fff3d6"
  warning-border: "#ecd193"
  danger: "#b42318"
  danger-soft: "#fdecea"
  danger-border: "#f3c1bb"
  handoff: "#5b3fc4"
  handoff-soft: "#f1edff"
  focus-ring: "#2563eb"
typography:
  body:
    fontFamily: "Inter, 'Segoe UI Variable Text', 'Segoe UI', system-ui, -apple-system, 'Helvetica Neue', Arial, sans-serif"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: 1.45
  body-large:
    fontFamily: "Inter, 'Segoe UI Variable Text', 'Segoe UI', system-ui, -apple-system, 'Helvetica Neue', Arial, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.55
  label:
    fontFamily: "Inter, 'Segoe UI Variable Text', 'Segoe UI', system-ui, -apple-system, 'Helvetica Neue', Arial, sans-serif"
    fontSize: "11px"
    fontWeight: 600
    lineHeight: 1.3
    letterSpacing: "0.06em"
  data:
    fontFamily: "'Cascadia Mono', 'Cascadia Code', ui-monospace, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"
    fontSize: "12px"
    fontWeight: 400
    lineHeight: 1.55
rounded:
  sm: "4px"
  md: "6px"
  lg: "8px"
  pill: "999px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "12px"
  lg: "16px"
  xl: "24px"
components:
  button-secondary:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text}"
    typography: "{typography.body}"
    rounded: "{rounded.md}"
    padding: "7px 12px"
  button-secondary-hover:
    backgroundColor: "{colors.surface-muted}"
    textColor: "{colors.text}"
    rounded: "{rounded.md}"
    padding: "7px 12px"
  button-primary:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.surface}"
    typography: "{typography.body}"
    rounded: "{rounded.md}"
    padding: "8px 15px"
  button-primary-hover:
    backgroundColor: "{colors.accent-hover}"
    textColor: "{colors.surface}"
    rounded: "{rounded.md}"
    padding: "8px 15px"
  panel:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.text}"
    rounded: "{rounded.lg}"
    padding: "12px"
  chip-neutral:
    backgroundColor: "{colors.surface-subtle}"
    textColor: "{colors.text-muted}"
    rounded: "{rounded.pill}"
    padding: "3px 9px"
  chip-success:
    backgroundColor: "{colors.success-soft}"
    textColor: "{colors.success}"
    rounded: "{rounded.pill}"
    padding: "3px 9px"
  chip-warning:
    backgroundColor: "{colors.warning-soft}"
    textColor: "{colors.warning}"
    rounded: "{rounded.pill}"
    padding: "3px 9px"
  chip-danger:
    backgroundColor: "{colors.danger-soft}"
    textColor: "{colors.danger}"
    rounded: "{rounded.pill}"
    padding: "3px 9px"
---

# Design System: Support Agents Console

## Overview

**Creative North Star: "The Instrument Panel"**

This system is a restrained, light developer console for a local lab. It treats agent routing as inspectable evidence: the answer matters, but the route (variant, handoff, tool call, guardrail) is equally visible. The visual language borrows the calm density of GitHub, Postman, and LangSmith without copying any product: white panels on a cool canvas, hairline borders, one action blue, and semantic colors used only for state.

The interface is built for a developer at a desk, not for marketing. Surfaces stay flat, copy is direct, data is aligned, and failures are named plainly. Motion is minimal and functional (a short rise on new turns, a quiet pulse while a run is in flight) and is suppressed under `prefers-reduced-motion`.

**Key Characteristics:**
- Three-pane operate surface: setup/cases, run thread, inspector.
- One accent (`#2563eb`) for action, focus, and selection; semantic green/amber/red/violet only for meaning.
- Flat panels, 8px radius, hairline borders, quiet shadows.
- Sans for UI, monospace for IDs, tool names, raw JSON, and timing data.
- Recorded runs are visibly labeled; errors name the problem and recovery.

## Colors

The palette is a cool neutral scale with one blue action color. Semantic hues carry status meaning and are never used as decoration.

### Primary
- **Console Blue** (`#2563eb`): Primary action, selected state, focus ring, active tabs, links-to-action. Hover deepens to `#1d4ed8`; soft tint `#eef4ff` marks selected rows/panels.

### Neutral
- **Canvas** (`#f4f5f7`): App background behind panels.
- **Surface** (`#ffffff`): Panels, inputs, bubbles, inspector.
- **Surface Muted** (`#f9fafb`): Hover rows, secondary surfaces.
- **Surface Subtle** (`#f1f3f6`): Chips, quiet fills, skeleton.
- **Border** (`#e3e6eb`): Default hairline separators and control borders.
- **Border Strong** (`#cdd3dc`): Hover/active border emphasis.
- **Ink** (`#12161d`): Primary text.
- **Ink Secondary** (`#39424f`): Supporting text.
- **Ink Muted** (`#5e6878`): Metadata and helper text.
- **Ink Faint** (`#64748b`): Small labels/icons; darkened for contrast on light surfaces.

### Semantic
- **Success** (`#157f3c` / soft `#e8f5ed`): Completed/success states.
- **Warning** (`#8a5300` / soft `#fff3d6`): Warnings, degraded endpoint, recorded caution.
- **Danger** (`#b42318` / soft `#fdecea`): Errors, guardrail trip, failed runs.
- **Handoff Violet** (`#5b3fc4` / soft `#f1edff`): Handoff/agent-transfer trace steps.

**The State-Color Rule.** Semantic colors appear only when they communicate state (endpoint, outcome, trace kind, alert). Blue is the only non-neutral accent for interaction.

## Typography

**UI Font:** Inter (self-hosted variable WOFF2, `ui/fonts/`), with Segoe UI/system fallbacks.
**Data Font:** Cascadia Mono, with system monospace fallbacks.

**Character:** Compact, neutral, and legible at high information density. Inter carries the product UI; monospace carries machine-readable values so route data reads as evidence.

### Hierarchy
- **Body** (400, 13px, 1.45): Default UI text, controls, trace details.
- **Body Large** (400, 14px, 1.55): Thread answer content.
- **Section Label** (600, 11px, uppercase, 0.06em tracking): Panel/section labels.
- **Micro Label** (600, 10-11px): Badges, step kinds, compact metadata.
- **Data** (mono, 12px, tabular numerals): IDs, tool names, model name, JSON, durations.

**The Data Rule.** Values the user may compare or copy (order IDs, tool calls, JSON, counts, timestamps, model id) use the mono/data treatment and tabular numerals where appropriate.

## Layout

The console is a CSS grid app: top bar + three columns (`288px` sidebar, flexible workspace, `372px` inspector). The page is full-height on desktop (`100vh` minus top bar), with internal pane scrolling.

- **Desktop (>1220px):** Three-pane grid, sticky-feeling internal scroll regions.
- **Medium (<=1220px):** Two columns; inspector drops below as a full-width panel.
- **Narrow (<=860px):** Stacked layout; variants become horizontal chips, cases become a horizontal scroller, composer sticks to bottom, inspector follows content.
- **Small (<=480px):** Model chip hidden, tighter padding/type sizing; no horizontal overflow.

Spacing rhythm is 4/8/12/16/24px. Primary reading content in the thread is constrained (`max-width: 780px`).

## Elevation & Depth

Depth is quiet and functional. Panels are mostly flat and separated by borders.

- **Default:** Flat surfaces + 1px borders.
- **Shadow sm** (`0 1px 2px rgba(16,24,40,0.05)`): Small controls/chips.
- **Shadow md** (`0 6px 16px -6px rgba(16,24,40,0.14), 0 2px 4px -2px rgba(16,24,40,0.06)`): Composer box and assistant bubble lift.
- **Focus:** 2px accent outline with offset; composer uses a soft accent ring.

No decorative dark mode, no glassmorphism, no hard offset shadows.

## Shapes

- **Radius scale:** 4px (small), 6px (buttons/inputs), 8px (panels/cards/bubbles), pill for status chips.
- **Borders:** 1px hairline; stronger border only for hover/selection emphasis.
- **Silhouette:** Rectangular, calm, tool-like. Selection is shown by tint + border color + small radio/active indicator, not by heavy fills.

## Components

### Top bar
- **Shape:** Full-width 60px bar, bottom border.
- **Content:** Brand mark/name, "Console" tag, endpoint status pill, model chip.
- **State:** Endpoint pill uses neutral/warn/danger semantic styles; dot reflects reachability.

### Variant list (sidebar)
- **Shape:** 8px selectable rows with radio indicator.
- **Content:** Variant id (mono), kind chip, plain-language summary.
- **State:** Hover uses muted surface; selected uses accent tint/border and stronger text.

### Sample case list
- **Shape:** 8px rows, two-line clamp.
- **Content:** Case number, expected category, prompt text.
- **State:** Selected row tinted accent-soft; keyboard arrow navigation supported.

### Thread turn
- **Shape:** User bubble right-aligned accent-tinted; assistant bubble full-width white panel.
- **Content:** Variant chip, outcome chip, toolcall chip, answer text, recorded label when applicable.
- **State:** Loading shows spinner/skeleton; error shows danger panel with Retry/Inspect raw; guardrail shows danger treatment and reason.

### Composer
- **Shape:** Bordered panel above sticky bottom area, 8px radius.
- **Content:** Textarea, variant context, Run agent primary action.
- **State:** Focus ring; invalid empty-submit shows inline error and red border; Run disables while request is in flight.

### Inspector
- **Shape:** Right panel with tabs (Trace/Answer/Raw), summary grid, trace list/raw JSON.
- **Content:** Run reference, outcome, agent path, tool count, duration; timeline steps; answer; raw JSON.
- **State:** Tabs support keyboard arrows; raw copy buttons disable when nothing to copy.

### Buttons
- **Primary:** Accent fill, white text, used only for Run agent.
- **Secondary/Ghost:** White/transparent with border; used for utility actions (Show recorded run, Clear thread, Copy).

## Do's and Don'ts

### Do:
- **Do** keep routing evidence visible: variant, agent path, tool calls, guardrail reason, and raw JSON.
- **Do** use semantic color only for state; keep accent blue for action/selection.
- **Do** label recorded data as recorded/not live.
- **Do** state failures plainly and include recovery ("Start the local endpoint configured in .env, then try again.").
- **Do** preserve keyboard access: tablist arrows, case-list arrows, focus-visible rings, disabled states.

### Don't:
- **Don't** hide routing behind a chat-only answer bubble.
- **Don't** fake a live answer when the model endpoint fails.
- **Don't** add decorative accent colors, gradients, glass, or ornamental motion.
- **Don't** use glyph icons as the icon system; use the existing inline SVG icons.
- **Don't** canonize detector/style drift (e.g. Inter-overused warning) as a new visual rule; keep the peer-benchmarked console face deliberate and documented.
