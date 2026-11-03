# Structured harness implementation

Goal: implement the existing approved harness direction with visible activity
and a final-answer phase that preserves research results.

Spec: `docs/superpowers/specs/2026-11-03-agent-harness-design.md`.

1. Pin the observed failure in provider-free tests: six research calls must
   lead to an answer-only request, never an unexecuted final tool; exhausted or
   failed runs retain real mod cards. Pin bounded context and malformed tools.
2. Extract fixed Markdown prompts and context construction, move schema/argument
   validation and tool execution into a registry, and implement the bounded
   runner, then apply Josiah's correction: natural default completion, optional
   budgets, and whole-round context compaction. Keep `Assistant`'s existing public entry points compatible.
3. Add fixed provider-stage callbacks for Grok. Answer-only output schemas must
   require `tool: null`; provider reasoning must never enter activity events.
4. Add compact elapsed time and durable activity disclosure to Chat. Verify live
   updates, safe text rendering, stopped/completed states, scroll preservation,
   reload and profile changes with the real renderer.
5. Expose shared tool schemas through MCP, add the profile-explicit loopback
   gateway and approval-only external proposal path. Verify a real stdio -> HTTP
   -> CKAN preview -> UI card roundtrip, replay and denied authority injection.
6. Run Python and Node suites, inspect the diff, deploy only after active runs
   finish, verify a read-only real-provider turn, and record the precise installed
   versus notarized-installer versions. Push private source with owner attribution
   and preserve local artifacts before checkout cleanup.
