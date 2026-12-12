# Workflow Design

## Purpose and operating boundaries

This document defines the end-to-end workflow for submitting a video URL, collecting publicly available content, preparing analysis, and presenting human-reviewable results. The workflow is read-only with respect to the target site: it may open a video for inspection, but it does not publish comments, likes, subscriptions, or other engagement actions. Draft actions remain pending until a human explicitly reviews and approves them through a separate, explicitly authorized action flow.

The system must comply with the applicable platform terms, privacy requirements, API policies, and configured allowlists. A safety failure is a terminal block for the job, not a reason to bypass a control.

## End-to-end workflow diagram

```mermaid
flowchart TD
    U[User submits video URL\nAPI or dashboard] --> V[Request validation\nidentity, schema, URL parsing]
    V --> O[Qwen3.5-9B local orchestrator\ncreates job and routes work]
    O --> S[Safety Agent\napproved URL list + rate limits]
    S -->|blocked| B[Blocked result\nreason + recovery guidance]
    S -->|allowed| P{Parallel processing}

    P --> A[Android/Pixel Engineer\nADB connect\nlaunch YouTube\nnavigate to video]
    P --> W[Website Adapter\ndetect structure\nhandle consent\nmap UI elements]
    P --> C[Content Extraction\nAPI or DOM\ntitle + description]

    A --> D[OCR / metadata extraction\nwhen needed]
    W --> D
    C --> D
    D --> R[Reconcile and validate\nsource, completeness, provenance]
    R --> T[Content processing]
    T --> SUM[Faithful summary]
    T --> DR[Draft comments / likes\nHUMAN REVIEW ONLY]
    SUM --> Q[Persist job results]
    DR --> Q
    Q --> H[Dashboard displays results\nand drafts pending approval]
    H --> X{Human approval?}
    X -->|No| N[Keep pending or discard]
    X -->|Yes| E[Separate authorized action flow\noutside this collection workflow]
```

### Control-flow guarantees

1. **Safety is a prerequisite**: no device navigation or collection starts until the Safety Agent approves the URL and current quota.
2. **Parallel work is isolated**: each child agent receives a scoped task and returns a typed result with provenance and errors.
3. **Partial results are visible but labeled**: a missing source is never silently replaced with an inference.
4. **No automatic engagement**: draft comments and likes are data records only; the collection workflow cannot publish them.
5. **Every transition is auditable**: record job ID, agent, timestamps, input references, status, retry count, and error code without storing secrets.

## Shared job contract

Every submitted job has a stable `job_id` and moves through these states:

`RECEIVED → VALIDATED → SAFETY_CHECKED → RUNNING → RECONCILING → PROCESSED → READY_FOR_REVIEW`

Terminal or operator-controlled states are:

`BLOCKED`, `FAILED_RETRYABLE`, `FAILED_TERMINAL`, `CANCELLED`, and `EXPIRED`.

Common fields:

- `job_id`: unique identifier.
- `video_url`: original URL preserved exactly, plus a normalized comparison form.
- `video_id`: parsed platform identifier when available.
- `requested_by`: authenticated user or dashboard session identifier.
- `source_refs`: API response, DOM snapshot, screenshot, OCR output, or metadata references.
- `status`, `error_code`, `error_message`, `retry_count`.
- `created_at`, `started_at`, `completed_at`, and `expires_at`.
- `policy_decision`: allow, block, or review-required, with the policy version.

Do not place API keys, access tokens, device credentials, or raw authentication cookies in job payloads or logs.

## Step-by-step interaction flow

### 1. Entry point: submit a video URL

**Actors:** user, REST API, dashboard, authentication/session layer.

**Inputs**

- Video URL submitted through the API or dashboard.
- Authenticated user/session context.
- Optional request preferences such as device type, locale, or requested output fields.
- Request idempotency key, if supplied.

**Processing**

1. Authenticate the caller and authorize access to the requested workflow.
2. Validate the request schema and preserve the literal submitted URL.
3. Parse the URL into platform, host, path, and candidate video ID without treating parsing as policy approval.
4. Create a job in `RECEIVED`/`VALIDATED` state and return the `job_id`.

**Outputs**

- API: `202 Accepted` with `job_id`, status, and status endpoint; validation failures return `400`/`422`.
- Dashboard: job card showing queued status and progress.
- Internal: immutable request envelope for the orchestrator.

**Errors and recovery**

- Missing or malformed URL: reject without queuing; show the exact validation issue; user corrects and resubmits.
- Unauthenticated or unauthorized request: return `401`/`403`; no downstream agent is invoked.
- Duplicate idempotency key: return the existing job rather than creating a second job.
- Database or queue outage: return a temporary error when safe; do not claim the job was accepted unless the job record was durably created. Retry submission with the same idempotency key.

### 2. Orchestration: local Qwen3.5-9B routes work

**Actor:** local Qwen3.5-9B orchestrator.

**Inputs**

- Validated job envelope.
- Agent capability registry and configured model routing policy.
- Current device availability, API credentials by reference, timeouts, and retry policy.

**Processing**

1. Acquire a job lease to prevent concurrent execution.
2. Select the applicable OpenAI child agents and create scoped task envelopes.
3. Apply deadlines, concurrency limits, cancellation propagation, and correlation IDs.
4. Dispatch the Safety Agent before any collection agent; dispatch allowed collection tasks in parallel after approval.

**Outputs**

- Child-task envelopes for the Android/Pixel Engineer, Website Adapter, Safety Agent, and processing agents.
- Job state transitions and progress events for the dashboard.
- Final aggregation request after child tasks complete or reach their allowed terminal states.

**Errors and recovery**

- Local orchestrator unavailable: leave the job queued and retry with a lease timeout; surface degraded service if the queue age exceeds the configured threshold.
- Child-agent timeout: cancel the child, record a typed timeout, and retry only when the task is idempotent and within the retry budget.
- Conflicting child results: do not choose silently; send the conflict to reconciliation with both provenance records.
- Lost worker heartbeat: reclaim the lease only after the lease timeout, then retry or mark `FAILED_RETRYABLE`.

### 3. Safety Agent: URL and rate-limit gate

**Inputs**

- Original and parsed URL.
- Approved host/channel/video list and policy version.
- Caller identity, recent job history, global/device/user quotas, and cooldown windows.

**Processing**

1. Check that the host, URL shape, and video identifier meet the configured approved-list policy.
2. Check per-user, per-device, global, API-quota, and concurrent-job limits.
3. Detect duplicate or recently processed requests where policy requires deduplication.
4. Emit an auditable allow/block decision before releasing work to collection agents.

**Outputs**

- `policy_decision`: `allow`, `block`, or `review_required`.
- Rule IDs, policy version, quota snapshot, and `retry_after` when applicable.

**Errors and recovery**

- URL not on approved list: block immediately; show the failed rule and allow the operator to update policy through an authorized configuration process. Never auto-expand the list.
- Rate limit exceeded: block or defer with `retry_after`; do not spin-retry.
- Policy store unavailable: fail closed (`review_required` or `BLOCKED`) and retry the policy lookup later.
- Ambiguous URL or redirect: stop navigation, preserve the redirect chain, and require a fresh safety decision for the final URL.

### 4. Parallel processing

After an `allow` decision, the orchestrator starts independent child tasks. Each task receives only the minimum data needed and returns structured output plus provenance.

#### 4.1 Android/Pixel Engineer

**Inputs:** approved URL, assigned authorized Pixel device, ADB configuration, YouTube package name, device timeout, and cancellation token.

**Processing:** connect through ADB; verify the device is authorized and healthy; launch the YouTube app; navigate to the approved video; capture UI state and screenshots only when needed for extraction or diagnostics.

**Outputs:** device/task status, observed URL/video ID, UI state, navigation timestamps, screenshots or UI hierarchy references, and a typed error list.

**Errors and recovery**

- Device absent or unauthorized: do not accept an authorization prompt automatically; mark device unavailable and retry on another authorized device or defer the job.
- ADB transport loss: collect diagnostics, reconnect within the retry budget, and resume from the last safe checkpoint rather than repeating uncontrolled actions.
- App missing, crash, or incompatible version: mark the device incompatible; operator updates the device/app and retries.
- Consent or unexpected UI: stop at the boundary, pass the state to the Website Adapter, and require explicit handling; do not click unknown controls.
- Video unavailable: return a terminal content-unavailable result; do not continue to engagement actions.

#### 4.2 Website Adapter

**Inputs:** approved URL, page/Android UI state, allowed interaction policy, consent policy, and known selectors/structure signatures.

**Processing:** detect the current site structure; identify the video page; handle only configured consent dialogs; map stable UI elements for title, description, metadata, and playback state; record selector and structure versions.

**Outputs:** normalized element map, consent outcome, DOM/UI references, detected structure version, and confidence per mapped field.

**Errors and recovery**

- Layout or selector drift: do not guess; capture a diagnostic snapshot, mark the adapter result `NEEDS_ADAPTER_UPDATE`, and fall back to an approved API path when available.
- Consent cannot be resolved: stop collection, report the blocking state, and require policy/operator action.
- Bot wall, login wall, or unexpected redirect: stop and return a blocked/unsupported result; never bypass it.
- Conflicting page identity: abort navigation and re-run safety against the observed final URL.

#### 4.3 Content Extraction

**Inputs:** approved video ID/URL, YouTube Data API credentials by secure reference, API quota, or the Website Adapter's mapped DOM/UI elements.

**Processing:** prefer the official API when authorized and available; otherwise extract title and description from the mapped DOM/UI; attach the source and retrieval timestamp to every field.

**Outputs:** normalized content record containing title, description, video ID, source (`api` or `dom`), retrieval time, language if known, confidence, and field-level provenance.

**Errors and recovery**

- API authentication, quota, or transient failure: retry only transient failures with backoff; use DOM fallback only if policy permits and the page was safely reached.
- Missing title/description: return partial content with explicit missing fields; do not invent values.
- API and DOM disagree: retain both values, flag the conflict, and defer resolution to reconciliation.
- Content removed/private/region restricted: return a terminal unavailable result and stop dependent processing.

### 5. OCR and metadata extraction (conditional)

**Inputs:** screenshots/UI hierarchy from the Android/Pixel Engineer, page metadata, captions/transcript when authorized, and the extraction request specifying the missing fields.

**Processing:** run OCR only on required visual regions; extract structured metadata from page or API responses; preserve image/source references and OCR confidence. OCR is supplementary and must not override a higher-confidence API or DOM value without a conflict record.

**Outputs**

- OCR text and bounding boxes, with confidence and language.
- Metadata fields such as channel, publish time, duration, tags, or captions when available and authorized.
- Field-level source and confidence records.

**Errors and recovery**

- Blurry, cropped, or low-confidence text: mark the field uncertain and request a clearer capture or use an authorized alternate source.
- Unsupported language: return `OCR_UNSUPPORTED_LANGUAGE` and retain non-OCR metadata.
- No permission to access an artifact: omit it and report the missing permission; never weaken access controls.

### 6. Reconciliation and validation

**Inputs:** outputs from Android/Pixel Engineer, Website Adapter, Content Extraction, OCR/metadata, and safety decision.

**Processing:** verify all outputs refer to the same approved video; compare duplicate fields by source precedence and confidence; validate required fields; attach provenance and completeness flags.

**Outputs:** a canonical content package, completeness score, conflict list, and processing eligibility decision.

**Errors and recovery**

- Identity mismatch: quarantine the package, mark `FAILED_TERMINAL` or `REVIEW_REQUIRED`, and do not summarize.
- Required data missing: continue only with a clearly labeled partial result if policy allows; otherwise retry the missing task.
- Unsafe or stale policy decision: invalidate the package and return to the Safety Agent before any further work.

### 7. Content processing

#### 7.1 Faithful summarization

**Inputs:** canonical content package, source provenance, language, requested length/style, and any partial-result warnings.

**Processing:** summarize only supported content; distinguish direct source facts from uncertainty; preserve important qualifications; never claim to have watched or verified content not present in the source package.

**Outputs:** summary, key points, source coverage, uncertainty markers, and processing model/version.

**Errors and recovery**

- Insufficient source material: return `SUMMARY_INSUFFICIENT_SOURCE` and show what is missing.
- Model timeout or transient failure: retry within the processing budget; preserve the canonical package.
- Unsupported language or malformed input: return a clear processing error and offer operator-selected translation/processing if permitted.

#### 7.2 Draft generation for human review only

**Inputs:** canonical content package, faithful summary, explicit user request for drafts, policy constraints, and draft templates.

**Processing:** generate optional comment or like recommendations as unexecuted drafts. Label every draft with its source basis, confidence, and review status. The processing worker has no tool permission to publish, like, subscribe, or otherwise mutate the external platform.

**Outputs:** draft records with text/action intent, rationale, source references, policy flags, `pending_human_review` status, and expiration time.

**Errors and recovery**

- Draft violates content or safety policy: suppress it and record the rule; do not silently rewrite it into an action.
- Low confidence or insufficient context: return no draft or mark it `needs_edit`.
- Duplicate draft: deduplicate by job and content fingerprint, preserving the review history.

### 8. Output: dashboard and pending approval

**Inputs:** job status, canonical content package, summary, optional drafts, provenance, warnings, and policy/audit records.

**Processing:** persist results atomically, publish a dashboard update, and render source/confidence indicators and all unresolved warnings. Draft actions are visibly separated from collected facts and marked `PENDING HUMAN APPROVAL`.

**Outputs**

- Dashboard result view with title, description, summary, metadata/OCR fields, source links, warnings, and draft actions.
- Job status endpoint and audit record.
- Optional export containing only authorized fields.

**Errors and recovery**

- Persistence failure: do not publish a success event; retry the transaction or mark the job recoverable.
- Dashboard update failure: retain the persisted result and let the client re-fetch by `job_id`.
- Stale result or expired draft: show it as expired and require a new collection/review cycle.
- Human rejects a draft: record rejection and keep the source result unchanged. No automatic retry should recreate the rejected action.

## Approval boundary

Human approval is outside the automated collection workflow. Approval must show the exact proposed action, target, source basis, and any policy warnings; it must require an authenticated user and an explicit confirmation. If an implementation later adds an execution flow, it must be a separately permissioned service with its own allowlist, rate limits, audit trail, cancellation, and post-action verification. The workflow described here never performs that execution.

## Observability and recovery summary

- **Correlation:** propagate `job_id` and `task_id` through API, orchestrator, child agents, storage, and dashboard events.
- **Retries:** use bounded exponential backoff with jitter only for transient, idempotent failures. Respect `retry_after` and platform/API quotas.
- **Checkpoints:** persist safety decision, device navigation checkpoint, source artifacts, reconciliation result, and processing result independently so a retry does not repeat completed side effects.
- **Fail closed:** policy-store failures, unknown URLs, unexpected UI, consent ambiguity, identity mismatch, and unauthorized devices block downstream work.
- **Cancellation:** user cancellation marks the job cancelled, propagates to child tasks, releases leases, and prevents later draft publication or approval prompts.
- **Data retention:** retain only the minimum screenshots, DOM/UI artifacts, and metadata needed for audit and recovery; apply configured deletion/expiration rules.
- **Metrics:** track queue age, safety blocks, API quota, device availability, adapter drift, extraction completeness, retry counts, processing latency, and pending-review age.
