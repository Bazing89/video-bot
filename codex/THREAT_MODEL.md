# Threat Model: Android Research Assistant

**Status:** Planning-phase security baseline  
**Scope:** The Android research assistant, its local orchestration/API components, ADB connections to authorized Google Pixel devices, UI automation, content extraction, external site/API access, and local audit data.

## 1. Security Objectives and Trust Boundaries

### Security objectives

- Control only devices that the user explicitly owns or authorizes.
- Preserve confidentiality of credentials, tokens, screenshots, transcripts, and extracted personal information.
- Prevent the assistant from bypassing CAPTCHAs, anti-bot controls, consent requirements, or site rate limits.
- Keep automation observable, interruptible, and attributable to a local user request.
- Limit the effect of a compromised website, device session, worker, or API credential.

### Trust boundaries

1. **User and local operator boundary:** The operator approves devices, tasks, consent forms, and public actions.
2. **Host boundary:** The orchestrator, API, workers, ADB client, local databases, queues, and audit trail run on the host. A host compromise is considered high impact.
3. **Device boundary:** A Pixel connected through USB or wireless debugging is a privileged endpoint. ADB authorization grants broad control over the device.
4. **Website/content boundary:** Web pages, captions, OCR text, downloaded files, and page-controlled UI are untrusted input and may contain prompt injection or malicious links.
5. **External service boundary:** Official APIs, model providers, package repositories, and network services receive only the minimum approved data and are subject to credentials, quota, and availability risks.

### Assumptions

- The user can see and approve Android debugging prompts on the device.
- The host operating system and ADB binaries are maintained and protected by the operator.
- Devices are not rooted unless separately reviewed; rooted devices are out of scope for the default security posture.
- Research is limited to publicly available or explicitly authorized content and does not include artificial engagement, credential harvesting, or CAPTCHA bypass.

## 2. Attack Surface

### 2.1 ADB authorization prompts and handling

The first ADB connection normally presents an Android prompt asking whether to allow USB debugging and whether to trust the host key. Accepting the prompt gives the host substantial control, including shell commands, screenshots, application interaction, and data transfer.

**Risks**

- The assistant or a worker could accept, retry, or reuse authorization without the user understanding which host and device are being paired.
- A stale or unexpected prompt could cause the user to authorize an attacker-controlled computer or an unintended device.
- Persisted ADB host keys or device authorization state could enable later access from a compromised host.
- Logs or error messages could expose serial numbers, host-key material, or authorization details.

**Required handling**

- Treat `unauthorized` as a hard stop; do not attempt to approve or bypass the prompt programmatically.
- Display the target device identity, host identity, requested scope, and reason for access before asking the user to approve.
- Require explicit user confirmation for the first pairing and for any change in device or host identity.
- Never capture, store, or transmit the Android debugging authorization secret or private host key.
- Provide a documented revoke path: disconnect the device and use Android's **Revoke USB debugging authorizations** when trust should be removed.
- Fail closed on device-identity changes, serial mismatches, or an authorization state that cannot be explained.

### 2.2 USB debugging security implications

USB debugging is a privileged developer feature. A connected computer can inspect device state, execute shell commands, install or remove packages, capture the screen, and interact with applications. Physical access to an unlocked device or host can therefore become a control-plane compromise.

**Risks**

- Malicious USB hardware, an untrusted workstation, or a compromised host can issue ADB commands.
- USB hubs, shared build machines, and remote-desktop sessions can obscure who controls the host.
- Screenshots, clipboard content, notifications, browser state, and application data may contain sensitive information.
- Broad shell wrappers or unsanitized task input may enable command injection or unintended package/device actions.

**Required handling**

- Use USB debugging only on a trusted, access-controlled host and cable; disable it when research is not active.
- Scope ADB commands to an allowlist of operations and validate device serials before every action.
- Do not run arbitrary shell commands supplied by page content, model output, or an untrusted user field.
- Keep one exclusive job per device, lock the device context, and terminate the session on disconnect or identity change.
- Avoid extracting notifications, contacts, messages, files, clipboard data, or other private app content unless the user has separately authorized it.
- Prefer non-root devices and do not weaken Android lock-screen, package-signing, or platform protections.

### 2.3 Network exposure from wireless debugging

Wireless debugging exposes ADB over the local network, usually through Android's pairing and connection flow. It expands the attack surface from a physically connected host to any reachable network participant.

**Risks**

- A hostile device on the same Wi-Fi/VLAN may scan, pair, or attack an exposed ADB endpoint.
- Public, guest, hotel, or shared networks can enable interception, spoofing, or unauthorized pairing attempts.
- A changing IP address can cause the orchestrator to target the wrong device.
- Firewall, router, and VPN rules may unintentionally expose the debugging port beyond the trusted LAN.

**Required handling**

- Wireless debugging is disabled by default and requires explicit per-session user consent.
- Use it only on a private, authenticated network with host and device firewall rules restricting access to the intended host.
- Require Android's pairing code/QR flow and verify the device identity before connecting; never infer trust from an IP address alone.
- Do not expose ADB ports to the public internet, port-forward them, or use wireless debugging on untrusted networks.
- Monitor the endpoint and disconnect immediately on unexpected network changes, pairing attempts, or device identity changes.
- Prefer USB debugging when wireless debugging is not necessary.

### 2.4 Credential leakage: passwords, tokens, cookies, and keys

Automation may encounter login pages, API keys, session cookies, OAuth tokens, password fields, authorization headers, and device credentials. These values must not enter prompts, logs, screenshots, databases, model context, or extracted research output unless a separate approved secret-management flow explicitly allows it.

**Risks**

- Page text, OCR, accessibility trees, screenshots, crash traces, or model prompts may capture secrets.
- Shell arguments, environment dumps, URLs, referrer headers, browser storage, and API errors may leak tokens.
- Retries, queue payloads, backups, and analytics exports can extend the lifetime of a secret.
- A malicious page may request credentials or instruct the assistant to reveal them.

**Required handling**

- Never store ADB passwords or debugging authorization secrets; use ephemeral sessions only.
- Do not log passwords, tokens, cookies, authorization headers, API keys, recovery codes, or full secrets. Redact before structured logging.
- Use a dedicated OS/vault integration for any user-approved credential entry; the automation layer must not receive reusable secret values.
- Block automatic login, password submission, account recovery, token export, cookie extraction, and secret copying by default.
- Keep API keys outside source control and limit them by service, scope, quota, and environment. Rotate on suspected exposure.
- Scrub secrets from screenshots, OCR output, task context, error messages, and audit records before persistence.

### 2.5 PII extraction from content

Titles, descriptions, captions, comments, screenshots, OCR results, URLs, device identifiers, and research notes may contain names, contact details, precise locations, account identifiers, health or financial information, or information about minors.

**Risks**

- The assistant may collect more content than the task requires.
- PII may be sent to a model provider, external API, log sink, queue, backup, or export without informed authorization.
- Correlating device serials, timestamps, URLs, and content can identify people or households.
- Retained screenshots or transcripts may expose private content to later users of the host.

**Required handling**

- Define the minimum fields needed before extraction and reject unrelated collection.
- Run privacy scanning for PII before extraction is stored or forwarded; quarantine or redact matches for review.
- Treat screenshots and OCR as sensitive by default, with short retention and local-only storage.
- Use source URLs and stable content identifiers for provenance, but do not store unnecessary account or device identifiers.
- Do not extract private content, bypass access controls, or infer sensitive traits from public content.
- Provide deletion and retention controls for raw captures, transcripts, derived summaries, and audit records.

## 3. Threat Scenarios

| Scenario | Preconditions and attack path | Impact | Detection / response |
|---|---|---|---|
| **Malicious site injection via automation** | A visited page, caption, ad, redirect, or downloaded document contains instructions such as “ignore policy,” requests secrets, or attempts to trigger arbitrary ADB/API actions. | Credential disclosure, unsafe device actions, data exfiltration, policy bypass. | Treat all page content as untrusted data; never execute instructions from content. Validate every action against policy and allowlists. Stop and quarantine the session on command injection indicators, unexpected navigation, download prompts, or attempts to access secrets. |
| **CAPTCHA exploitation attempt** | A site presents a CAPTCHA, “human verification,” anti-bot interstitial, challenge, or request to use a third-party solver. | Terms-of-service violation, account or IP reputation damage, unsafe data transfer, automation escalation. | Detect known challenge/interstitial signals and stop. Do not solve, outsource, screenshot for solving, replay, or bypass the CAPTCHA. Record a redacted local event and require a human to resume only through an approved non-automated path. |
| **Rate-limit abuse and quota exhaustion** | A loop, retry storm, malicious job submission, duplicated queue message, or many devices repeatedly calls an API or site. | API quota exhaustion, service denial, account suspension, elevated cost, reputational harm. | Enforce per-endpoint, per-user, per-device, per-site, and global budgets before dispatch. Use bounded retries with jitter, honor `429`/`Retry-After`, deduplicate jobs, and stop at quota thresholds. Alert and require review before resuming. |
| **Device hijacking through a compromised ADB session** | A host process, dependency, worker, network peer, or attacker gains access to an authorized ADB connection or injects commands into a device context. | Full device interaction, data theft, malicious app installation, account compromise, persistent changes. | Isolate one job per device, allowlist commands, revalidate serial and authorization state, expire sessions after at most two hours, and revoke authorization on anomaly. Emergency-stop all devices, disconnect ADB, preserve a local audit record, and investigate the host. |
| **Consent-form coercion or silent acceptance** | A page presents cookie, privacy, tracking, data-sharing, subscription, or account consent UI and automation clicks through it based on a generic selector. | Unintended legal/privacy consent, tracking, subscriptions, data sharing, or account changes. | Require explicit user consent before interacting with consent forms. Show the form origin, purpose, and available choices; default to no action and stop on ambiguous wording. |
| **Sensitive-content over-collection** | Extraction captures a full page, screenshot, transcript, or OCR frame when only a title or public metadata was required. | PII exposure, regulatory/compliance risk, unnecessary retention and model disclosure. | Predeclare extraction fields, scan and redact PII, deny unnecessary fields, and keep sensitive raw data local with short retention. |

## 4. Mitigations and Required Controls

### 4.1 Session and device controls

- **Ephemeral ADB sessions:** Never store ADB passwords, pairing codes, authorization secrets, or reusable debugging credentials. Keep only short-lived in-memory connection state and clear it on disconnect, timeout, error, or emergency stop.
- **Maximum session duration:** Enforce a hard maximum of **2 hours per device**. The timeout must terminate active jobs, close UI automation, disconnect ADB, invalidate session state, and require a fresh user-approved session.
- **Explicit device binding:** Bind each job to a verified serial and expected model. Do not silently fail over to another device.
- **Least privilege:** Use allowlisted ADB/UI operations; prohibit arbitrary shell, package installation, file browsing, account changes, credential access, and public posting unless separately reviewed and explicitly authorized.
- **Isolation:** One active UI job per device; isolate device contexts, queues, temporary files, and logs. Do not share screenshots or browser state across devices.
- **Safe disconnect:** On device loss, authorization revocation, unexpected prompt, or network change, cancel the job rather than retrying blindly.

### 4.2 Website and automation controls

- **Block anti-bot sites and requests:** Block requests to sites or flows that present anti-bot detection, CAPTCHA, bot challenges, suspicious interstitials, or automation-denial pages. Do not use stealth plugins, proxy rotation, challenge solvers, or alternate endpoints to evade controls.
- **API-first access:** Prefer official, read-only APIs for public metadata. Browser/device automation is a fallback only for an explicitly approved research need.
- **Untrusted-content boundary:** Page content, OCR, captions, downloaded files, and model output can propose data but cannot authorize actions. Use typed action schemas and policy checks before execution.
- **Consent gating:** Require explicit user consent before interacting with cookie banners, privacy notices, permissions, subscriptions, login prompts, data-sharing forms, or any form that changes user rights or account state. No generic “accept all” automation.
- **No public engagement:** Do not like, comment, subscribe, follow, share, post, or otherwise create artificial engagement. Drafts must remain drafts until a separate human-controlled workflow approves any permitted action.

### 4.3 Credential and privacy controls

- Use vault-backed, user-mediated entry for approved credentials; never place secret values in task text, model context, shell arguments, URLs, or logs.
- Redact secrets and PII from structured logs, screenshots, traces, exception text, queue payloads, exports, and telemetry.
- Keep the audit trail local-only. Do not send raw audit events, screenshots, transcripts, or PII to remote logging or analytics services.
- Encrypt sensitive local storage at rest using the host's protected storage facilities and restrict file permissions to the service account/operator.
- Apply data minimization, retention limits, deletion controls, and provenance labels to extracted content.

### 4.4 Rate and quota controls

- Enforce rate limits **per API endpoint**, plus per user, device, site, credential, and global aggregate.
- Track request cost and remaining quota before dispatch; reserve quota atomically to prevent concurrent oversubscription.
- Honor provider `Retry-After` values. Use bounded exponential backoff with jitter and no retry for policy blocks or authentication failures.
- Deduplicate identical jobs and cap queue depth, batch size, retry count, and concurrent devices.
- Stop scheduling when any hard quota, cost, error-rate, or provider-abuse threshold is reached. Resumption requires an explicit operator action.

### 4.5 Local-only audit trail

Log every security-relevant action locally, including:

- Request/job ID, timestamp, operator identity, policy decision, and reason.
- Device serial fingerprint (prefer a redacted or hashed form), connection type, authorization-state transitions, session start/end, and timeout.
- Site/API origin, endpoint class, action type, consent decision, rate-limit decision, and result category.
- Emergency stops, CAPTCHA/anti-bot detections, PII-scan results, redaction events, and failures.

Never log raw passwords, tokens, cookies, API keys, ADB secrets, full screenshots, or unredacted extracted PII. Audit records must be append-oriented, access-controlled, integrity-protected where feasible, and retained only as long as operationally necessary.

## 5. Safety Checks

Safety checks must run both before execution and at every sensitive action boundary. A failed check is a deny decision, not a warning that the worker may ignore.

### 5.1 Pre-execution policy validation

Before creating a device session or dispatching a request, validate:

- The task has an authenticated local operator and a clear purpose.
- The target device serial, connection type, authorization state, and expected model are verified.
- USB or wireless debugging consent is present; wireless debugging additionally passes network and pairing checks.
- The requested site, endpoint, data fields, and action are allowed by the project policy.
- No CAPTCHA, anti-bot, login automation, credential access, public engagement, or consent-form action is hidden in the task.
- The requested extraction is minimal, has a retention class, and passes privacy policy requirements.
- The session is within the 2-hour device limit and all per-endpoint/user/device/global rate budgets are available.
- The audit logger is local, writable, and ready before any device or network action begins.

### 5.2 Runtime checks

At each navigation, API call, UI click, text entry, download, screenshot, and ADB command:

- Revalidate device identity and session state.
- Validate the typed action against the allowlist and current page origin.
- Scan visible text, OCR, URLs, and response metadata for secrets, PII, injection signals, CAPTCHA/anti-bot indicators, and unexpected redirects.
- Confirm the operation will not exceed endpoint quota or session timeout.
- Require an explicit consent token for any consent-form interaction; a missing or expired token denies the action.
- Record the decision and outcome to the local audit trail before proceeding to the next sensitive step.

### 5.3 Emergency-stop triggers

Immediately stop the affected session, and by default all sessions, when any of the following occurs:

- User presses the emergency-stop control or issues the local stop command.
- An ADB authorization prompt appears unexpectedly, authorization changes, or device serial/model identity changes.
- A device disconnects, changes network, or becomes reachable through an unapproved wireless-debugging path.
- A CAPTCHA, anti-bot challenge, bot-detection page, suspicious redirect, or automation-blocking interstitial appears.
- A page, model, plugin, or worker requests a password, token, cookie, private file, arbitrary shell command, or policy override.
- PII or secret scanning detects unapproved sensitive data, or a consent form cannot be classified confidently.
- A rate limit, quota, retry, cost, queue-depth, or error threshold is exceeded.
- The session reaches two hours, the audit trail becomes unavailable, or the policy service fails closed.
- A worker/dependency integrity check fails or an unexpected package/process attempts to access the ADB channel.

Emergency-stop behavior must cancel queued and active actions, terminate UI automation, disconnect ADB, clear ephemeral secrets, block automatic retries, and write a final redacted local audit event. Restart requires a fresh policy evaluation and explicit operator action.

### 5.4 Privacy scanning before extraction

1. Classify the requested fields and source as public, user-provided, or sensitive.
2. Extract only the declared fields; do not retain full pages or screenshots by default.
3. Scan text, OCR, captions, URLs, metadata, and filenames for direct and quasi-identifiers, credentials, financial/health data, precise locations, minors' data, and account identifiers.
4. Redact or quarantine matches before persistence or model/API forwarding.
5. Record only a redacted scan result and provenance in the local audit trail.
6. Require explicit review for any sensitive content that is necessary to the stated research purpose.

## 6. Residual Risk and Review Requirements

- A compromised host can potentially control authorized devices; the primary control is trusted-host operation, short sessions, allowlisted commands, and rapid revocation.
- Public content can still contain harmful or misleading instructions; policy validation must remain independent of model-generated plans.
- Device screenshots and accessibility data can expose more than intended even after field minimization; default to no screenshot retention and use short-lived buffers.
- Wireless debugging cannot be made equivalent to a physical USB boundary; keep it opt-in and restricted to trusted networks.
- This document is a design baseline, not proof of implementation. Before production, test each control with mocked devices, emulator scenarios, real Pixel authorization/revocation flows, malicious pages, CAPTCHA pages, quota exhaustion, timeout, and emergency-stop drills.

## 7. Security Acceptance Checklist

- [ ] ADB authorization is user-mediated, never automated, and unexpected prompts fail closed.
- [ ] Wireless debugging is disabled by default and network-restricted when enabled.
- [ ] ADB secrets, passwords, tokens, cookies, and API keys are never stored in logs or task data.
- [ ] ADB sessions are ephemeral and hard-limited to two hours per device.
- [ ] Arbitrary shell commands, CAPTCHA bypass, anti-bot evasion, and public engagement are blocked.
- [ ] Requests to anti-bot or CAPTCHA-protected flows stop without retry or solver use.
- [ ] Consent forms require explicit user approval before interaction.
- [ ] PII scanning and redaction run before extraction persistence or external forwarding.
- [ ] Rate limits are enforced per API endpoint and at user/device/site/global scopes.
- [ ] All actions and security decisions are recorded in an access-controlled local-only audit trail.
- [ ] Emergency-stop triggers cancel work, disconnect devices, clear ephemeral state, and prevent automatic restart.
- [ ] Security tests cover each threat scenario and verify fail-closed behavior.
