# Structured Vector harness

Requested by Josiah: make the existing agent harness well structured and show
useful activity while a request runs. This increment implements the architecture
already outlined in `docs/agent-harness-capabilities.md`.

## Scope and approach

Keep the local Python implementation and current provider adapters. Separate
editable prompt files, bounded context construction, the five-tool registry and
the orchestration loop into `kerbal/harness/`. `Assistant` remains the connection
and transport facade; `Conversations` remains the durable, profile-bound run
coordinator. CKAN validation and `ChatActions` retain all write authority.

A framework migration would add dependencies without improving this immediate
workflow. Josiah subsequently requested natural termination instead of fixed
research limits; that correction is part of this implementation.

## Behavior

- Prompt files describe the assistant, managed versus legacy proposal behavior,
  and finalization. Catalog/tool data are evidence, not instructions. No prompt
  can authorize an operation or change the user's tab.
- Context includes the selected profile and at most 16 recent messages, 4,000
  characters each and 24,000 conversation characters total. Keep the latest user
  turn; retain full local history separately. No automatic long-term memory.
- Default to natural completion, with no round/call/overall-time cap. Retain Stop
  and a 120-second timeout for each provider request. Condense oldest complete
  tool rounds above a 48,000-character working-history target, preserving the
  latest whole round, call/result pairs and required provider signatures. Optional
  explicit budgets retain a tool-free final-answer phase for embedding/tests.
- If time, connection or tool limits prevent a full answer, preserve verified
  mod references and produce a useful partial result. Incomplete change batches
  continue through the existing partial-result approval policy.
- Activity reports observable stages: waiting for a provider, authenticating
  its cached session, searching, reading mod details, preparing proposals and
  summarizing results. Never persist or display provider thought/reasoning text.
- Chat shows the current stage, elapsed time, and an expandable recent activity
  trail so quick tool steps remain visible. Updates preserve scroll position,
  focus, expanded activity and profile isolation; Stop remains available.

## Validation and delivery

Reproduce budget exhaustion with injected provider responses before changing the
runner. Test finalization refusal of tools, malformed arguments, bounded context,
partial-card persistence, provider failure and cancellation. Exercise the real
renderer with live activity and reload/profile switching in isolated data, then
run the existing Python/Node suites. Validate the installed app after deployment.
The notarized alpha installer remains a distinct, versioned artifact; changing
the development app does not update that existing signed image.

## MCP portability (Josiah's follow-up)

Expose the shared registry through the existing MCP stdio adapter. Canonical
`vector_*` tools require explicit profiles; profile discovery excludes paths and
AI settings. External proposals use stable request IDs and the same CKAN/action
coordinator, always requiring approval in Vector. No MCP Apply, permission-mode
change, credential or arbitrary-file tool is exposed. The six existing `ksp_*`
readers remain compatible. A small idle poll discovers external proposals in the
current workspace without navigating or redrawing an unchanged page.

No shell access, arbitrary filesystem capabilities, dependencies, save/craft
features, external web search or automatic memory are added.
