# OpenAI Child Agents API Reference

**Status:** Internal contract (planning/implementation reference)  
**Version:** 1.0  
**Owner:** Orchestration layer  
**Scope:** OpenAI child agents invoked by Hermes delegation

This document defines the application-level contract between the local Qwen orchestrator and the OpenAI child agents. Hermes provides process isolation and delegation; this document defines the payloads, routing semantics, result envelope, and operational rules used by this project.

> The examples use Python-like pseudocode for the Hermes `delegate_task` call. The exact tool signature is provided by the installed Hermes runtime. The JSON envelopes below are the stable contract between the orchestrator and child agents.

## 1. Architecture and invariants

- The **Qwen3.5-9b orchestrator** plans, routes, injects context, handles retries, and combines results.
- **Every child task is routed to an OpenAI model** through Hermes delegation. The orchestrator must not silently execute a child task itself when the route requires an OpenAI agent.
- Child agents receive an isolated context and terminal session. They do not inherit conversational context unless the orchestrator injects it explicitly.
- Child agents must not commit changes, modify Hermes skills, or broaden the task without an explicit instruction in the task context.
- Safety rules are hard gates: no artificial engagement, no CAPTCHA or anti-bot bypass, no credential harvesting, and no public action without explicit human approval.
- The project-wide concurrency limit is **four child agents**, matching `.orchestrator_config.yaml`.
- Results are machine-readable first and human-readable second.

### 1.1 Agent registry

| Agent ID | Role | Typical work | Default model route |
|---|---|---|---|
| `product_architect` | Requirements and workflow design | Requirements, adapter boundaries, threat model, rate limits | `gpt5.6-luna` |
| `android_engineer` | Pixel/ADB implementation | Device discovery, UI automation, health and reconnection | `gpt5.6-luna` |
| `website_adapter` | Site adapter implementation | URL parsing, consent handling, block detection, UI mapping | `gpt5.6-luna` |
| `content_extraction` | Metadata and transcript extraction | Captions, OCR, provenance, source metadata | `gpt5.6-luna` |
| `summarization` | Faithful analysis and drafts | Summaries, sensitive-content flags, clearly labeled drafts | `gpt5.6-luna` |
| `safety` | Policy and privacy controls | Preflight checks, PII scanning, stop conditions, runtime limits | `gpt5.6-luna` |
| `qa` | Test strategy and validation | Unit, emulator, integration, and real-device test plans | `gpt5.6-luna` |
| `documentation` | User and developer documentation | Setup, configuration, troubleshooting, API references | `gpt5.6-luna` |

The registry is logical: an implementation may use one OpenAI model deployment with different system prompts, or separate deployments. The route must remain OpenAI for all rows.

## 2. Agent interface

### 2.1 Invocation through Hermes

The orchestrator invokes one child with a self-contained goal and context:

```python
result = delegate_task(
    goal="Implement the requested ADB device-health check and tests.",
    context={
        "contract_version": "1.0",
        "agent_id": "android_engineer",
        "task_id": "device-health-042",
        "project_root": "C:/Users/sahit/video-bot",
        "requested_files": [
            "devices/health_monitor.py",
            "tests/test_health_monitor.py"
        ],
        "acceptance_criteria": [
            "Disconnected devices are reported without raising an unhandled exception",
            "Tests cover connected, unauthorized, and offline states",
            "No credentials or device contents are logged"
        ],
        "source_context": {
            "relevant_files": ["devices/device_context.py"],
            "prior_results": [],
            "constraints": ["Do not commit", "Do not edit files outside requested_files"]
        },
        "debug": False
    },
    option="gpt5.6-luna"
)
```

For independent work, dispatch a batch. Hermes may execute the batch in parallel subject to its configured child limit:

```python
results = delegate_task(tasks=[
    {
        "goal": "Define the adapter interface and URL parsing tests.",
        "context": make_context("website_adapter", "adapter-001")
    },
    {
        "goal": "Define the device-health test matrix using the existing device context.",
        "context": make_context("qa", "qa-001")
    }
], option="gpt5.6-luna")
```

Use one task per owned file set. Do not run parallel children that edit the same file or depend on one another's unverified output.

### 2.2 Required context injection

The orchestrator **must** inject all fields below for every child invocation:

| Field | Type | Required | Description |
|---|---|---:|---|
| `contract_version` | string | yes | Must be `1.0` for this document. |
| `agent_id` | enum string | yes | One ID from the agent registry. |
| `task_id` | string | yes | Stable unique ID for logs, retries, and correlation. |
| `project_root` | string | yes | Absolute repository path available to the child. |
| `requested_files` | string[] | yes | Files the child may inspect or modify. Empty for analysis-only tasks. |
| `acceptance_criteria` | string[] | yes | Verifiable conditions for success. |
| `source_context` | object | yes | Relevant files, decisions, prior results, and constraints. |
| `safety_constraints` | string[] | yes | Project safety rules applicable to the task. |
| `timeout_seconds` | integer | yes | Hard execution limit selected by the router. |
| `debug` | boolean | yes | Enables diagnostic metadata without exposing secrets. |

Recommended `source_context` shape:

```json
{
  "relevant_files": [
    {"path": "devices/device_context.py", "reason": "Existing device identity contract"}
  ],
  "design_decisions": [
    "Use per-device context isolation",
    "Stop on human-verification or CAPTCHA screens"
  ],
  "prior_results": [],
  "constraints": [
    "No public interaction",
    "Do not commit changes",
    "Do not invent unavailable APIs"
  ]
}
```

Context injection rules:

1. Inject only the minimum relevant source material; prefer file paths plus excerpts over the entire repository.
2. Preserve identifiers, URLs, error strings, and configuration values exactly.
3. Redact credentials, tokens, cookies, and personal data before injection.
4. When chaining, pass the previous agent's **verified** result, not merely its prose claim.
5. State whether the task is analysis-only, documentation-only, or allowed to edit files.
6. Include the test or verification command the parent will run.

### 2.3 Response format expectations

A child must return exactly one JSON object matching the standard result envelope in Section 3. Markdown may appear only inside `summary` or `details`. If the child cannot produce valid JSON, the orchestrator treats the result as a protocol error and retries once with `debug: true`.

A successful result must state:

- what was changed or concluded;
- the exact files touched (or `[]` for no file changes);
- commands/tests actually run and their observed outcomes;
- unresolved issues and follow-up work;
- structured handoff data for downstream agents.

A child must never claim a test passed unless it ran the test or received a verified result from the parent.

## 3. Standard response schemas

### 3.1 Result envelope

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "urn:video-bot:openai-child-agent-result:1.0",
  "type": "object",
  "required": [
    "contract_version", "task_id", "agent_id", "status",
    "summary", "artifacts", "verification", "handoff", "error"
  ],
  "properties": {
    "contract_version": {"const": "1.0"},
    "task_id": {"type": "string", "minLength": 1},
    "agent_id": {"type": "string", "minLength": 1},
    "status": {"enum": ["completed", "partial", "blocked", "failed"]},
    "summary": {"type": "string"},
    "artifacts": {
      "type": "object",
      "required": ["files_changed", "files_created", "patch_available"],
      "properties": {
        "files_changed": {"type": "array", "items": {"type": "string"}},
        "files_created": {"type": "array", "items": {"type": "string"}},
        "patch_available": {"type": "boolean"},
        "notes": {"type": "string"}
      },
      "additionalProperties": false
    },
    "verification": {
      "type": "array",
      "items": {
        "type": "object",
        "required": ["command", "result"],
        "properties": {
          "command": {"type": "string"},
          "result": {"enum": ["passed", "failed", "not_run"]},
          "observed": {"type": "string"}
        },
        "additionalProperties": false
      }
    },
    "handoff": {
      "type": "object",
      "required": ["data", "next_actions"],
      "properties": {
        "data": {"type": "object"},
        "next_actions": {"type": "array", "items": {"type": "string"}},
        "depends_on": {"type": "array", "items": {"type": "string"}}
      },
      "additionalProperties": false
    },
    "error": {
      "type": ["object", "null"],
      "properties": {
        "code": {"type": "string"},
        "message": {"type": "string"},
        "retryable": {"type": "boolean"},
        "cause": {"enum": ["timeout", "rate_limit", "model", "context", "tool", "policy", "validation", "unknown"]}
      },
      "required": ["code", "message", "retryable", "cause"],
      "additionalProperties": false
    }
  },
  "additionalProperties": false
}
```

For `status: "completed"`, `error` must be `null`. For `partial`, `blocked`, or `failed`, `error` is required and must explain the next safe action. `verification` remains present even when empty.

### 3.2 Error conventions

Use stable error codes:

| Code | Meaning | Retry policy |
|---|---|---|
| `CHILD_TIMEOUT` | Hard timeout reached | Retry once with a smaller scope or a different OpenAI route. |
| `CHILD_RATE_LIMITED` | Provider or deployment rate limit | Exponential backoff; then use another OpenAI deployment. |
| `CHILD_INVALID_JSON` | Result envelope could not be parsed or validated | Retry once with debug enabled and a schema reminder. |
| `CHILD_CONTEXT_MISSING` | Required context was absent or contradictory | Repair context and retry on the same route. |
| `CHILD_TOOL_FAILURE` | A command, device, or dependency failed | Retry only if transient; otherwise return `blocked`. |
| `CHILD_POLICY_BLOCKED` | Requested action violates safety constraints | Do not retry with the same request; return `blocked`. |
| `CHILD_VALIDATION_FAILED` | Acceptance criteria were not met | Fix the task or send to a stronger OpenAI agent. |
| `CHILD_UNKNOWN` | Unclassified failure | Retry once, then escalate and preserve diagnostics. |

Never put secrets in `error.message`, `summary`, logs, or `debug_trace`.

### 3.3 Context handoff

The parent passes a verified result downstream like this:

```json
{
  "prior_results": [
    {
      "task_id": "extract-017",
      "agent_id": "content_extraction",
      "status": "completed",
      "verified": true,
      "handoff": {
        "data": {
          "title": "Example title",
          "caption_language": "en",
          "source_url": "https://example.invalid/video"
        },
        "next_actions": ["Summarize only the supplied transcript"]
      }
    }
  ]
}
```

The downstream agent must treat `verified: false` or a non-completed status as untrusted input and must not silently fill missing fields.

## 4. Routing rules

Routing is pattern-based, explicit, and deterministic. The router evaluates normalized task text, requested capabilities, safety classification, and dependencies in that order.

### 4.1 Primary patterns

| Pattern or capability | Target | Example |
|---|---|---|
| `create new file`, `implement`, `write code`, `add endpoint` | `gpt5.6-luna` → implementation specialist | “Create `devices/adb_manager.py`.” |
| `write tests`, `unit test`, `integration test`, `test plan` | `gpt5.6-luna` → `qa` prompt | “Write emulator tests for reconnect handling.” |
| `fix code`, `debug`, `refactor` | `gpt5.6-luna` → relevant engineering agent | “Fix the unauthorized-device state transition.” |
| `ADB`, `Pixel`, `uiautomator`, `device health` | `android_engineer` | “Add screenshot capture with bounded size.” |
| `YouTube URL`, `Vimeo`, `consent`, `CAPTCHA`, `adapter` | `website_adapter` | “Detect a block page and stop.” |
| `caption`, `transcript`, `OCR`, `metadata`, `provenance` | `content_extraction` | “Extract a WebVTT track and preserve its source URL.” |
| `summarize`, `draft`, `sensitive content` | `summarization` | “Produce a faithful summary; label any comment as draft.” |
| `privacy`, `PII`, `stop`, `policy`, `safety` | `safety` | “Review this workflow before execution.” |
| `explain architecture`, `requirements`, `workflow`, `threat model` | `product_architect` | “Define the adapter boundary.” |
| `documentation`, `setup`, `troubleshooting`, `API reference` | `documentation` | “Document ADB pairing.” |
| `route task`, `combine results`, `recover error` | Orchestrator (`qwen3.5`) | “Choose the next child and merge results.” |

### 4.2 Conflict and precedence rules

1. **Safety wins.** Any task involving public interaction, credentials, bypassing a block, or ambiguous authorization is sent to `safety` before implementation.
2. **Explicit agent IDs win** when the request is authorized and compatible with the task.
3. **Specific capability wins** over generic verbs: `ADB + create file` routes to `android_engineer`, not a generic coder.
4. **Dependency order wins**: extraction must finish and be verified before summarization; safety preflight must pass before device or website execution.
5. **Unknown tasks** go to `product_architect` for decomposition, not directly to implementation.

### 4.3 Error fallback behavior

- **Timeout:** cancel the child, preserve partial diagnostics, retry once with a reduced context and a different OpenAI route/deployment. If the retry times out, return `blocked`.
- **Rate limit:** exponential backoff (`2s`, `4s`, `8s`, bounded by the task deadline), then use a different OpenAI deployment. Never fall back to a non-OpenAI child for a child task.
- **Invalid output:** retry once with `debug: true`, schema reminder, and the original task ID plus `attempt: 2`.
- **Missing or bad context:** repair the brief and retry on the same model; escalation is not a substitute for missing requirements.
- **Tool or device failure:** classify transient versus persistent. Retry transient failures once; return `blocked` for disconnected devices, human verification, or policy stops.
- **Policy failure:** do not retry automatically. Ask for explicit human clarification or stop.
- **Repeated model failure:** escalate to the strongest configured OpenAI route and record the original and replacement route in telemetry.

Every retry must retain `task_id`, increment `attempt`, and include `previous_error` without secrets.

## 5. Usage examples

### 5.1 Product architecture request

```python
result = delegate_task(
    goal="Define the interface for approved website adapters and the block/stop states.",
    context={
        "contract_version": "1.0",
        "agent_id": "product_architect",
        "task_id": "arch-001",
        "project_root": "C:/Users/sahit/video-bot",
        "requested_files": ["codex/WORKFLOW_DESIGN.md"],
        "acceptance_criteria": [
            "Defines adapter inputs, outputs, and stop conditions",
            "Does not include CAPTCHA bypass behavior",
            "Identifies open decisions"
        ],
        "source_context": {"relevant_files": ["codex/PROJECT_SPEC.md"], "prior_results": [], "constraints": ["Analysis first"]},
        "safety_constraints": ["Respect site ToS", "Stop on human verification"],
        "timeout_seconds": 300,
        "debug": False
    },
    option="gpt5.6-luna"
)
```

### 5.2 Android implementation request

```python
result = delegate_task(
    goal="Implement ADB discovery with explicit connected, unauthorized, and offline states.",
    context=make_context(
        agent_id="android_engineer",
        task_id="adb-014",
        requested_files=["devices/adb_manager.py", "tests/test_adb_manager.py"],
        acceptance_criteria=[
            "Uses adb devices -l",
            "Returns structured states",
            "Never logs credentials or private device contents",
            "Tests pass with mocked adb output"
        ]
    ),
    option="gpt5.6-luna"
)
```

### 5.3 Website adapter and extraction chain

```python
adapter = delegate_task(
    goal="Parse the supplied approved video URL and return adapter metadata; stop on block or consent failure.",
    context=make_context(
        agent_id="website_adapter",
        task_id="adapter-022",
        requested_files=["web_adapters/base_adapter.py"],
        acceptance_criteria=["Returns normalized site and video ID", "Rejects unsupported hosts"]
    ),
    option="gpt5.6-luna"
)

if adapter["status"] == "completed":
    extraction = delegate_task(
        goal="Extract metadata and captions using only the verified adapter result.",
        context=make_context(
            agent_id="content_extraction",
            task_id="extract-023",
            requested_files=["tasks/data_collection.py"],
            acceptance_criteria=["Preserves source URLs", "Labels unavailable captions", "Runs provenance checks"],
            prior_results=[verified_result(adapter)]
        ),
        option="gpt5.6-luna"
    )
```

### 5.4 Summary chain with safety gate

```python
safety_result = delegate_task(
    goal="Run a pre-execution policy and privacy review for this read-only research task.",
    context=make_context(
        agent_id="safety",
        task_id="safety-030",
        requested_files=[],
        acceptance_criteria=["Explicitly states allowed actions", "Flags PII risks", "Defines stop conditions"]
    ),
    option="gpt5.6-luna"
)

if safety_result["status"] == "completed" and safety_result["handoff"]["data"].get("approved") is True:
    summary = delegate_task(
        goal="Create a faithful summary from the verified transcript. Any public-facing text must be labeled DRAFT.",
        context=make_context(
            agent_id="summarization",
            task_id="summary-031",
            requested_files=[],
            acceptance_criteria=["No invented facts", "Separates source facts from inference", "Labels drafts"],
            prior_results=[verified_result(safety_result), verified_result(extraction)]
        ),
        option="gpt5.6-luna"
    )
else:
    summary = blocked_result("Safety approval was not granted")
```

### 5.5 Parallel execution

Run independent analysis tasks in one batch, up to the configured concurrency limit:

```python
results = delegate_task(tasks=[
    {"goal": "Review device context boundaries.", "context": make_context("android_engineer", "review-1")},
    {"goal": "Review adapter interface boundaries.", "context": make_context("website_adapter", "review-2")},
    {"goal": "Build the test matrix.", "context": make_context("qa", "review-3")}
], option="gpt5.6-luna")
```

Do not parallelize a safety gate with the action it is meant to approve, and do not parallelize tasks that write the same file.

### 5.6 Debug mode toggles

Normal mode:

```json
{"debug": false}
```

Debug mode is for protocol, routing, and tool diagnosis only:

```json
{
  "debug": true,
  "debug_options": {
    "include_route_decision": true,
    "include_timing": true,
    "include_tool_names": true,
    "include_prompt_text": false
  }
}
```

Debug mode may include route, latency, retry, and tool-name metadata. It must never include prompt secrets, API keys, cookies, access tokens, passwords, raw personal data, or complete private device dumps. Disable it after the failing attempt.

## 6. Performance guidelines

### 6.1 Token and timeout budgets

Budgets are starting points, not provider guarantees. The orchestrator should set the smallest budget that can satisfy the acceptance criteria and record actual usage when available.

| Task class | Suggested input budget | Suggested output budget | Timeout |
|---|---:|---:|---:|
| Routing/classification | 1,000–2,000 tokens | 500–1,000 | 30–60s |
| Small file or focused patch | 3,000–6,000 | 1,000–3,000 | 120–180s |
| Test implementation | 4,000–8,000 | 2,000–4,000 | 180–300s |
| Cross-module feature | 8,000–16,000 | 3,000–8,000 | 300–600s |
| Architecture/threat-model review | 5,000–12,000 | 2,000–6,000 | 180–300s |
| Documentation/API reference | 4,000–10,000 | 3,000–8,000 | 180–300s |

If the task needs more context than the budget permits, split it by owned files or stages rather than silently truncating requirements.

### 6.2 Parallel patterns

- Parallelize independent, read-heavy reviews and test planning.
- Serialize dependent chains: `safety → adapter/device action → extraction → summarization`.
- Keep total active children at or below `max_concurrent_subagents: 4`.
- Partition file ownership before dispatch; a child must not edit another child's files.
- Aggregate results in the orchestrator and run the final verification centrally.
- Prefer a batch call for independent children to reduce orchestration overhead.

### 6.3 Cost optimization

1. Route simple, fully specified tasks to the least expensive OpenAI deployment that passes the acceptance criteria.
2. Use compact file excerpts and structured handoffs instead of repeating full transcripts.
3. Cache stable architecture decisions and pass their hashes/IDs with short summaries.
4. Ask for one focused deliverable per child; broad prompts create retries and expensive corrections.
5. Run deterministic validation locally before invoking another model.
6. Retry context/specification errors on the same route after fixing the brief; only model failures justify escalation.
7. Use parallelism for independent work, but not when merge conflicts or duplicate context erase the savings.
8. Stop early on policy blocks, human-verification screens, or missing authorization.
9. Record token usage, latency, retries, and outcome per `task_id` so routing can be tuned from real results.

### 6.4 Observability fields

For each invocation, log a redacted record containing:

```json
{
  "task_id": "adb-014",
  "agent_id": "android_engineer",
  "route": "gpt5.6-luna",
  "attempt": 1,
  "status": "completed",
  "latency_ms": 4200,
  "input_tokens": 5200,
  "output_tokens": 1800,
  "retries": 0,
  "verification": "passed"
}
```

Do not log raw prompts, credentials, cookies, private device data, or unredacted transcripts.

## 7. Implementation checklist

Before dispatch:

- [ ] Agent ID and OpenAI route are explicit.
- [ ] `task_id`, timeout, acceptance criteria, and requested files are present.
- [ ] Relevant context is injected and secrets are redacted.
- [ ] Safety constraints and authorization boundaries are stated.
- [ ] Parallel file ownership and dependencies are clear.

After return:

- [ ] Result envelope validates against Section 3.
- [ ] Files changed match the declared scope.
- [ ] Tests/commands were actually run and recorded.
- [ ] Downstream context contains only verified results.
- [ ] Failures are classified before retry or escalation.
- [ ] Parent performs final verification before reporting completion.

## 8. Configuration alignment

The current repository configuration in `.orchestrator_config.yaml` establishes:

- Qwen3.5 as orchestrator for planning, routing, context management, and recovery.
- `gpt5.6-luna` as the OpenAI coding route for implementation, tests, refactoring, file creation, and API work.
- Four maximum concurrent subagents.
- Pattern examples for `create new file`, `write tests`, `fix code`, `explain architecture`, and `route task`.

When a deployment endpoint or model name changes, update the runtime configuration and this registry together. Do not put API keys in this document or in YAML committed to the repository; use the configured secret store/environment mechanism.
