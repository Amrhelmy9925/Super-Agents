# Architecture

## Overview

The project is a customer-support agent application with three composition patterns:

1. **Agent as tool** — `CentralSupport` delegates FAQ requests to `KnowledgeAssistant`.
2. **Triage handoffs** — `CentralSupport` hands order requests to `OrdersAgent` and complaint requests to `ComplaintsAgent`.
3. **Guardrailed triage** — the triage router is wrapped with a security/topic input guardrail that trips before specialist routing.

## Runtime flow

```text
CLI (support_agents.runner)
  -> select agent variant
  -> load evals/data/sample_02.jsonl
  -> run each case with Agent Runner
  -> write evals/data/agent_model_answer.jsonl
  -> Promptfoo evaluates answers and tool usage
```

## Main modules

- `support_agents.config`: loads `.env`, reads `MODEL_API_KEY`, `MODEL_BASE_URL`, and `MODEL_NAME`, and creates an `OpenAIResponsesModel` backed by the configured model endpoint.
- `support_agents.tools`: mock order lookup/cancellation, complaint intake, payment methods, and FAQ retrieval tools.
- `support_agents.agent`: baseline single agent and `run_once`.
- `support_agents.router`: agent-as-tool, handoff, and guardrailed triage builders.
- `support_agents.guardrails`: structured security/topic guardrail verdict and non-parallel input guardrail.
- `support_agents.runner`: dataset runner, JSONL writer, and CLI entrypoint.

## Evaluation

`evals/promptfooconfig.yaml` uses the local `echo` provider for already-generated answers. Rubric assertions call the configured model endpoint through `openai:responses:cxa/gpt-5.6-luna` with `apiKeyEnvar: MODEL_API_KEY`.

Metrics:

- Question-answer relevance.
- Tool alignment.
- Optional answer alignment rubric, commented out by default.

Generated evaluation output and local viewer data are ignored by git:

- `evals/data/agent_model_answer.jsonl`
- `.promptfoo/`
