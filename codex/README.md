# Planning & Analysis Workspace

This directory contains architectural and analysis documents that freeze design decisions before implementation begins.

**Contents:**
- `PROJECT_SPEC.md` - Overall project specification, architecture diagram, child agent roles
- `THREAT_MODEL.md` - Security considerations, attack surface, mitigation strategies  
- `WORKFLOW_DESIGN.md` - End-to-end interaction flow diagrams and control logic
- `API_REFERENCE.md` - Contract between orchestrator and OpenAI child agents

**Commit policy:** These documents define the implementation boundary. Do not commit partial implementations alongside these planning docs—only architecture-first documentation gets committed to this branch until Phase 1 scaffolding is ready.

**Status:** All three documents are authored in `codex/`. Ready for commit to preserve architecture before coding begins.
