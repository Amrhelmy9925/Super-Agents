# Support Agents

Customer support agents built with the OpenAI Agents SDK, with tool calling, specialist routing, input guardrails, and Promptfoo-based evaluation. Model traffic uses a local OpenAI-compatible model endpoint.

## Layout

```text
src/support_agents/
  config.py       Model client setup
  tools.py        Mock order, complaint, payment, and FAQ tools
  agent.py        Baseline support agent
  router.py       Agent-as-tool, triage handoffs, and guardrail composition
  guardrails.py   Security/topic input guardrail
  runner.py       Dataset runner and JSONL writer
  __main__.py     python -m support_agents entrypoint

evals/
  promptfooconfig.yaml   Promptfoo rubrics and grader provider
  load_tests.py          JSONL test-case adapter
  data/sample_02.jsonl   Sample evaluation inputs

scripts/
  check_setup.py   Offline project checks
  chat_once.py     Single-question model smoke prompt
  smoke_agent.py   Baseline agent smoke test
  run_eval.py      Run Promptfoo evaluation
  promptfoo.mjs    Pinned local Promptfoo launcher
  console_server.py  Local support-console server (stdlib)

ui/
  index.html / styles.css / app.js  Support console UI

tests/
  test_tools.py    Tool behavior tests
  test_agent.py    Agent composition tests
  test_runner.py   Dataset and JSONL tests

docs/
  architecture.md
```

## Console

The local support console runs each variant and shows the answer next to its routing trace (agents, handoffs, tool calls, guardrail verdict).

![Support console showing a guardrail-tripwire run](docs/console.png)

## Agent Flow

```mermaid
flowchart TD
    U[User message] --> V{Variant}

    V -->|AGENT_AS_TOOL| C1[CentralSupport]
    C1 -->|tool call| KA[KnowledgeAssistant]
    KA --> FAQ1[FAQ_retrieval]

    V -->|TRIAGE| C2[CentralSupport / Triage]
    C2 -->|handoff: order/cancel/status| OA[OrdersAgent]
    C2 -->|handoff: complaint/return/defect| CA[ComplaintsAgent]
    C2 --> FAQ2[FAQ_retrieval]
    OA --> O1[lookup_order]
    OA --> O2[cancel_order]
    OA --> O3[check_payment_methods]
    CA --> CP[raise_complaint]

    V -->|GUARDRAIL| G[Input guardrail\nsecurity + topic check]
    G -->|pass| C2
    G -->|tripwire| X[[Blocked: no agent/tools run]]
```

## Setup

Requires Python 3.12 or newer and Node.js 24 LTS.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm ci --ignore-scripts --registry=https://registry.npmjs.org
```

Create `.env` from `.env.example` and set `MODEL_API_KEY`. Optional overrides:

```dotenv
MODEL_BASE_URL=http://localhost:20128/v1
MODEL_NAME=cxa/gpt-5.6-luna
```

Never commit or print `.env`.

## Usage

PowerShell:

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe scripts\check_setup.py
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Run a baseline prompt through the configured model endpoint:

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe scripts\chat_once.py "What payment methods do you accept?"
```

Run a support-agent variant over the sample dataset:

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m support_agents --variant TRIAGE
.\.venv\Scripts\python.exe -m support_agents --variant AGENT_AS_TOOL
.\.venv\Scripts\python.exe -m support_agents --variant GUARDRAIL
```

Run the local support console:

```powershell
.\.venv\Scripts\python.exe scripts\console_server.py
# http://127.0.0.1:8765
```

Default dataset: `evals/data/sample_02.jsonl`  
Default output: `evals/data/agent_model_answer.jsonl`

## Evaluation

Validate Promptfoo configuration without API calls:

```powershell
node .\scripts\promptfoo.mjs validate config -c .\evals\promptfooconfig.yaml
```

Run the evaluation and open the local viewer:

```powershell
.\.venv\Scripts\python.exe scripts\run_eval.py
node .\scripts\promptfoo.mjs view
```

Promptfoo grades generated answers with `cxa/gpt-5.6-luna` through the configured model endpoint. It reads `MODEL_API_KEY` from `.env`.

## Notes

- Model calls can incur usage in your model-provider accounts.
- `scripts/check_setup.py` and unit tests make no API calls.
- `scripts/smoke_agent.py`, `scripts/chat_once.py`, agent runs, and Promptfoo rubrics call the model endpoint.
