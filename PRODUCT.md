# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Stack

Plain HTML/CSS/JS, served by a small Python standard-library HTTP server that calls the agent code directly. No frontend build step.

## Users

Primary user (inferred from the repository): a developer working through the guided lab, building and comparing support-agent composition patterns on a local machine. Their job is to send a customer message to a chosen agent variant and understand how the request was routed and answered.

## Product Purpose

Support Agents is a customer-support agent lab built with the OpenAI Agents SDK, tool calling, specialist routing, and input guardrails, with Promptfoo-based evaluation. The console surface makes the three composition patterns (AGENT_AS_TOOL, TRIAGE, GUARDRAIL) directly runnable and observable: send a message, see the answer, and see which agent, handoff, tool, or guardrail handled it.

## Positioning

The console is wired to the real agent variants and mock tools in this repository, not a mock chat demo. It exposes the routing path (agent, handoff, tool calls, guardrail verdict) alongside the answer, so the composition pattern itself is the visible result.

## Operating Context

- Runs locally during the guided lab; Python 3.12+ and the repo's `.venv`.
- Model traffic goes through an OpenAI-compatible endpoint configured in `.env` (`MODEL_API_KEY`, optional `MODEL_BASE_URL`, `MODEL_NAME`).
- Mock data: orders `A123-456` (WAITING_FOR_PAYMENT), `A123-457` (IN_TRANSIT), `A123-458` (DELIVERED); static FAQ list; sample dataset at `evals/data/sample_02.jsonl` (18 cases).
- Existing CLI workflow: `python -m support_agents --variant <TRIAGE|AGENT_AS_TOOL|GUARDRAIL>` runs the dataset and writes `evals/data/agent_model_answer.jsonl`.
- No credentials are shown or entered in the UI; `.env` stays server-side.

## Capabilities and Constraints

- Three real agent variants from `src/support_agents/router.py`: AGENT_AS_TOOL (`CentralSupport` delegating to `KnowledgeAssistant`), TRIAGE (`CentralSupport` handing off to `OrdersAgent` and `ComplaintsAgent`), GUARDRAIL (triage wrapped with the security/topic input guardrail).
- Real tools: `lookup_order`, `cancel_order`, `raise_complaint`, `check_payment_methods`, `FAQ_retrieval`.
- Guardrail trip produces `[GUARDRAIL] Tripwire triggered` in the runner.
- Agent calls can fail or be slow when the local model endpoint is unavailable; the UI must show that state plainly and must not fabricate answers.
- UI is plain HTML/CSS/JS with a Python stdlib server; no npm/frontend dependencies.
- No authentication, persistence, or multi-user support is needed for the local lab console.

## Brand Commitments

- Console direction chosen deliberately as the category standard (clean light three-pane developer console, no stylistic quirk), executed at full craft without irony or smuggled quirk.
- Craft peers named by the user: GitHub, Postman, LangSmith. Their clarity, density, and interaction polish set the quality bar.

## Evidence on Hand

- `evals/data/sample_02.jsonl`: 18 real lab test inputs with expected tool, answer, and category.
- `evals/data/agent_model_answer.jsonl`: an existing sample run of model answers and tool-call sequences for those 18 inputs (used as replay/example material where labeled).
- `src/support_agents/tools.py`: actual mock orders and FAQ answers.
- No real customer data, production logs, or brand assets exist; none may be fabricated.

## Product Principles

- Show the mechanism: routing, handoffs, tool calls, and guardrail outcomes are first-class, not hidden behind an answer bubble.
- Operate on the real lab: variants, tools, and cases come from this repository.
- Never fake a run: unreachable model or failed tool is stated as an error, not filled with invented output.
- Keep the local workflow fast: no build step, works beside the CLI and Promptfoo flow.

## Accessibility & Inclusion

No product-specific accessibility requirement has been established.
