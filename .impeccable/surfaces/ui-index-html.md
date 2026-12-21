---
version: 1
slug: "ui-index-html"
primary_target: "ui/index.html"
related_targets: []
---

# Support Console — ui/index.html

Mode: Operate
Audience: a developer in the Support Agents guided lab, at a local desk, comparing the three agent composition patterns.
Job: choose AGENT_AS_TOOL, TRIAGE or GUARDRAIL, send a typed question or a sample case from `evals/data/sample_02.jsonl`, read the answer, and read the route (agents, handoff, tool calls, guardrail outcome).
Constraints: plain HTML/CSS/JS served by a Python standard-library server that calls the repo's real agent code; live runs need the configured model endpoint; a recorded run from `evals/data/agent_model_answer.jsonl` is labelled as recorded; the UI never fabricates an answer.

## Direction contract

THESIS: A clean light three-pane developer console where the route (variant, agent, handoff, tool, guardrail) is as legible as the answer; it refuses the chat-only demo that hides routing and refuses decorative skins.
OWN-WORLD: Restrained neutral scale (cool grey canvas, white panels, hairline borders), one blue accent for actions and selection, semantic green, amber and red only for state; compact sans UI with monospace for data; flat surfaces, 8px radii, quiet layered shadows; tabular numerals and aligned trace rows.
STORY: Pick a variant, load or type a case, run it, read the answer, then read the trace to see which agent, handoff, tool or guardrail produced it; a missing endpoint or failed run is stated plainly with its recovery.
FIRST VIEWPORT: 64px top bar with brand, endpoint status and model; 280px left sidebar with three variant rows and the 18-case sample list; central run column with the active case thread and pinned composer whose primary action "Run agent" sits bottom right; 360px right inspector with Trace, Answer and Raw tabs.
FORM: Category standard (canon) chosen on reroll, executed at full craft; peer craft bar named by the user: GitHub, Postman, LangSmith. seed:027f3183103da5cb
FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance.
