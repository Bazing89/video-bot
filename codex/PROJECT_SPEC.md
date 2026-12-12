# Android Research Assistant for Google Pixel Devices

## Executive Summary

This project reimagines the existing video-bot repository as a **user-supervised Android research assistant** specifically designed for Google Pixel devices. The system uses ADB, UIAutomator2, and Android Accessibility APIs to control Pixel phones connected via USB debugging or wireless debugging, enabling legitimate content research, analysis, and summarization workflows.

---

## Core Objectives

### Primary Goals
1. **Device Control**: Manage multiple Pixel devices via ADB with real-time health monitoring
2. **Content Access**: Navigate approved video websites on Android with human-like interaction patterns
3. **Data Extraction**: Safely collect titles, descriptions, captions, transcripts, and metadata
4. **Summarization**: Generate faithful summaries of content (not automatically posted)
5. **Drafting**: Create optional likes/comments for explicit human approval only
6. **Safety First**: Never create artificial engagement; require confirmation before public actions

### Safety Constraints (Non-Negotiable)
- **NEVER** create artificial engagement (likes, comments, subs, follows, shares, posts)
- **NEVER** bypass CAPTCHAs or anti-bot systems
- **ALWAYS** stop when site blocks automation or requests human verification
- **ALWAYS** respect ToS, rate limits, login requirements, opt-out mechanisms
- **PROVIDE** emergency-stop command and session duration limits
- **LOG** all actions to auditable local log (no external transmission)
- **NEVER** harvest credentials, cookies, or personal data

---

## Target Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    User Interface Layer                       │
│    Dashboard / CLI → Orchestrator (qwen3.5-9b local)        │
│  Routes to OpenAI child agents for specialized work          │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│                   Orchestration Layer                         │
│  ┌──────────────────────────────────────────────────────┐   │
│  │         Orchestrator (qwen3.5-9b local)              │   │
│  │ - Task routing, error handling, context management   │   │
│  └──────────────────────────────────────────────────────┘   │
│  Routes child tasks TO OPENAI MODELS ONLY                     │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│                   OpenAI Child Agents (Parallel)              │
│  ┌──────────────┐ ┌──────────────┐ ┌─────────────────────┐   │
│  │ Product      │ │ Android      │ │ Website Adapter     │   │
│  │ Architect    │ │ Engineer     │ │ Engineer            │   │
│  └──────────────┘ └──────────────┘ └─────────────────────┘   │
│  ┌──────────────┐ ┌──────────────┐ ┌─────────────────────┐   │
│  │ Content      │ │ Summarization│ │ Safety              │   │
│  │ Extraction   │ │ Agent        │ │ Agent               │   │
│  └──────────────┘ └──────────────┘ └─────────────────────┘   │
│  ┌──────────────┐ ┌──────────────┐ ┌─────────────────────┐   │
│  │ Documentation│ │ QA Agent     │ │ (Reserved for future)│   │
│  └──────────────┘ └──────────────┘ └─────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│                   Device Automation Layer                     │
│  ┌─────────────────┐     ┌───────────────────────┐        │
│  │   ADB Commands  │     │  UI Automation        │        │
│  │ (discovery,     │     │  (uiautomator2)       │        │
│  │ install, health)│     │  (screenshots, taps)  │        │
│  └─────────────────┘     └───────────────────────┘        │
│    per-device context isolation                             │
└─────────────────────────────────────────────────────────────┘
```

---

## Child Agent Specifications

All child agents MUST use OpenAI models via Hermes delegation. The local qwen3.5-9b handles only orchestration, routing, and error recovery.

### 1. Product Architect
**Role:** Define requirements, workflows, limitations, threat model  
**Responsibilities:**
- Map user-supplied video URLs to approved site adapters
- Define interaction patterns per website (YouTube, Vimeo, etc.)
- Establish rate limit budgets per operation
- Document safety boundaries and stop conditions

### 2. Android/Pixel Engineer  
**Role:** ADB connection management, UI automation, recovery  
**Responsibilities:**
- `adb devices -l` discovery and connection handling
- Screenshot capture/compression
- Tap/swipe/gesture sequences
- Text entry (passwords handled via vault)
- App launch/pause/exit workflows
- USB reconnection recovery logic

### 3. Website Adapter Engineer  
**Role:** Per-site adapters, consent handling, block detection  
**Responsibilities:**
- Parse video URLs to extract site-specific endpoints
- Detect consent forms (Cookiebot, etc.) and handle acceptance
- Identify CAPTCHA/blocking pages; stop gracefully
- Map UI elements to clickable coordinates for each site

### 4. Content Extraction Agent  
**Role:** Descriptions, captions, OCR, metadata, source URLs  
**Responsibilities:**
- Extract video title, description from API or page DOM
- Locate caption tracks (VTT, WebVTT) and extract text
- Use OCR for on-screen metadata (view counts, timestamps)
- Preserve original source URLs with provenance tracking

### 5. Summarization Agent  
**Role:** Faithful summaries and comment drafts  
**Responsibilities:**
- Generate content summaries faithful to source
- Label all generated comments clearly as "draft"
- Never submit without explicit user approval
- Flag sensitive or controversial content for review

### 6. Safety Agent  
**Role:** Policy checks, privacy controls, stop conditions  
**Responsibilities:**
- Pre-execution policy validation against safety rules
- Privacy scanning for PII before extraction
- Monitor session duration; enforce max runtime limits
- Implement emergency-stop triggers

### 7. QA Agent  
**Role:** Unit, emulator, integration, real-Pixel test plans  
**Responsibilities:**
- Unit tests for each agent module
- Emulator testing (Android emulator or mock devices)
- Integration tests across agent boundaries
- Real-device validation plan for Pixel hardware

### 8. Documentation Agent  
**Role:** Setup, ADB pairing, configuration, troubleshooting  
**Responsibilities:**
- Write setup instructions (ADB enablement, USB debugging)
- Configuration schema and environment variable docs
- Troubleshooting guide (common errors, recovery steps)
- Usage examples and API reference

---

## Repository Structure (Planned)

```
video-bot/
├── codex/                          # Planning & analysis branch
│   ├── PROJECT_SPEC.md            # This file
│   ├── THREAT_MODEL.md            # Security analysis
│   └── WORKFLOW_DESIGN.md         # Interaction flow diagrams
│
├── api/                            # FastAPI backend (existing)
│   ├── app.py
│   ├── config.py                  # New: Configuration loading
│   └── routes/
│       ├── views.py               # Existing view endpoints
│       ├── auth.py
│       ├── verification.py        # New: View verification
│       └── devices.py             # New: Device management
│
├── devices/                        # ADB device management (new)
│   ├── __init__.py
│   ├── adb_manager.py             # Discovery, connection
│   ├── device_context.py          # Per-device async context
│   ├── ui_automation.py           # uiautomator2 wrapper
│   ├── health_monitor.py          # Health checks, reconnect
│   └── mock_device.py             # Test mocks (Phase 2)
│
├── tasks/                          # Async job processors (existing + new)
│   ├── __init__.py
│   ├── base.py                    # AbstractJob base class
│   ├── view_generation.py         # Existing: adapt to ADB
│   └── data_collection.py         # New: Caption/metadata fetch
│
├── models/                        # Database models (existing + extended)
│   ├── __init__.py
│   ├── base.py                    # SQLAlchemy base (new)
│   ├── device.py                  # Device model
│   ├── job.py                     # Job model
│   └── analytics.py               # Analytics aggregation
│
├── web_adapters/                  # Site-specific adapters (new)
│   ├── __init__.py
│   ├── base_adapter.py            # Abstract adapter class
│   ├── youtube_adapter.py         # YouTube site handler
│   ├── vimeo_adapter.py           # Vimeo site handler
│   └── consent_handlers/          # Cookie, GDPR handlers
│
├── tools/                         # Utilities (new)
│   ├── adb_helper.py              # ADB command wrapper
│   ├── youtube_api_client.py      # YouTube API client
│   ├── screenshot_manager.py      # Capture/compression
│   ├── logging_config.py          # Structured logging setup
│   └── vault_loader.py            # Credential vault integration
│
├── dashboard/                     # Web UI (existing HTML, new features)
│   ├── index.html                 # Dashboard
│   ├── styles.css
│   └── scripts.js
│
├── tests/                         # Test suite (existing + new)
│   ├── test_adb_discovery.py     # Device discovery tests
│   ├── test_view_generation.py   # View job tests
│   ├── test_concurrent_devices.py# Multi-device concurrency
│   └── mocks/                     # Mock device implementations
│
├── docs/                          # Documentation (existing + new)
│   ├── BROWSER_AUTOMATION_METHODS.md  # Existing: update to ADB
│   ├── RUN_INSTRUCTIONS.md           # Existing: expand with ADB setup
│   ├── TECHNICAL_DOCUMENTATION.md    # Existing: add agent API refs
│   ├── ADB_SETUP_GUIDE.md            # New: Windows/Android device prep
│   └── AGENT_API_REFERENCE.md        # New: OpenAI child agent specs
│
├── db/                            # Database layer (existing + new)
│   ├── __init__.py
│   ├── sqlite.py                  # Local SQLite connection
│   ├── postgres.py                # PostgreSQL for analytics
│   └── migrations/                 # Alembic scripts
│
├── config.example.env             # Existing: expand with ADB settings
├── requirements.txt               # Existing: add uiautomator2, etc.
├── docker-compose.prod.yaml       # Existing
└── README.md                      # Existing: update focus
```

---

## Implementation Phases

### Phase 1: Core Infrastructure (Week 1-2) - **This Branch**
- [ ] Extend database schema with Device, Job, Analytics tables (existing models extended)
- [ ] Implement ADB manager for device discovery/connection
- [ ] Create async task processor base class  
- [ ] Set up local SQLite + Redis infrastructure
- [ ] Define OpenAI child agent routing configuration
- [ ] Write threat model documentation

### Phase 2: Device Automation Layer (Week 3-4)
- [ ] Build UI automation wrapper around uiautomator2
- [ ] Implement job scheduling and routing logic
- [ ] Add screenshot capture/compression utilities
- [ ] Write mock device support for testing
- [ ] Create base website adapter class

### Phase 3: API & Dashboard (Week 5-6)
- [ ] Implement REST endpoints for device/job management
- [ ] Update existing views.py to integrate ADB processing
- [ ] Create HTML dashboard for monitoring
- [ ] Add credential vault integration

### Phase 4: Integration Testing (Week 7-8)
- [ ] Write unit tests for ADB manager mocks
- [ ] Test concurrent job processing with multiple devices
- [ ] Validate device reconnect handling
- [ ] Performance test under load

### Phase 5: Production Hardening (Week 9-10)
- [ ] Security review of all components
- [ ] Add monitoring/metrics exports
- [ ] Document deployment procedures
- [ ] Write migration guide for existing installations

---

## Next Actions

Commit planning documents to the feature branch before implementing any code. This ensures:
1. Architecture is frozen in place
2. Safety constraints are documented
3. All agent responsibilities are clear

**To be committed:**
- `codex/PROJECT_SPEC.md` (this file)
- `codex/THREAT_MODEL.md`  
- `codex/WORKFLOW_DESIGN.md`

**After planning docs, implement:**
- Phase 1 infrastructure components
- OpenAI child agent routing setup
- No code for public interaction yet (awaiting safety review)

---

**Status:** Planning phase - architecture frozen  
**Branch:** `codex/pixel-research-assistant` (do not push to main)  
**Child Agents:** All routed to OpenAI via Hermes delegation only
