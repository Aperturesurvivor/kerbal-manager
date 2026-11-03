# Vector harness

Build 35 implements a small provider-independent harness. No agent framework or
new dependency is required. The earlier capability sketch remains the roadmap;
this document describes the implemented boundary.

```mermaid
flowchart LR
    Chat[Built-in agent] --> Runner[Natural-completion runner]
    Prompts[Markdown prompts + bounded context] --> Runner
    Runner --> Registry[Shared typed tool registry]
    External[External MCP client] --> MCP[MCP stdio adapter]
    MCP --> Registry
    Registry --> Services[Vector catalog / inventory / diagnosis]
    Registry --> Proposals[Profile-bound proposals]
    Proposals --> Validation[CKAN + permission / recovery coordinator]
    Validation --> Approval[Automatic built-in policy or UI approval]
```

## Code map

| Component | Responsibility |
| --- | --- |
| `kerbal/harness/prompts/*.md` | System behavior, managed/legacy proposals and final answer instructions |
| `kerbal/harness/prompts.py` | Load only fixed local prompt files; version the prompt contract |
| `kerbal/harness/context.py` | Validate user/assistant messages and build bounded profile context |
| `kerbal/harness/tools.py` | Shared schemas, argument validation, profile rechecks and bounded tool results |
| `kerbal/harness/runner.py` | Provider/tool loop, context compaction, optional budgets, activity and partial evidence |
| `kerbal/assistant.py` | Saved connection settings and transport facade |
| `kerbal/providers.py`, `kerbal/grok.py` | Provider wire formats and isolated Grok subscription transport |
| `kerbal/conversations.py` | Durable runs, idempotency, cancellation, complete local history and profile revision |
| `kerbal/permissions.py` | Resolve, approve/apply and verify through the existing deterministic coordinator |
| `kerbal/mcp.py` | External stdio transport over the same registered controls |
| `web/activity.js` | Observable activity trail and elapsed time, without hidden reasoning |

## Run contract

Provider context keeps up to 16 recent messages, 4,000 characters per message and
24,000 conversation characters total. The latest user turn is retained. Complete
local history remains separate; no automatic long-term memory is created. The profile context contains name, game version, managed/configured state
and captured permission mode, without installation paths or credentials.

The default run has no fixed number of research rounds, tool calls or overall
wall-clock deadline. It finishes when the model answers, the user presses Stop,
or a provider connection fails. Individual provider requests time out after
120 seconds. Permission, changed-profile, CKAN and recovery checks still apply.

Working tool history targets 48,000 serialized characters in addition to the
recent conversation. When needed, complete oldest tool rounds are condensed into
bounded historical evidence; the latest whole round is always retained. Tool
calls/results and provider signatures are never split. Condensed observations
are explicitly historical, may omit details, and cannot authorize changes.

Embedders/tests may opt into finite `RunLimits`. Only those runs use an
answer-only finalization phase when their research budget ends. It offers no
tools and never executes a returned tool. Batched calls remain paired even when
an explicit budget prevents their execution.

If a limit or connection failure prevents completion, verified mod references
survive in a partial reply and still render catalog cards after reload. Proposed
changes are retained; incomplete built-in batches require approval through the
existing partial-result policy. Stop and changed-profile checks retain authority
throughout the run. A successful model response never proves file installation.

## Tools and authority

`search_mods`, `inspect_mod`, `installed_mods`, `diagnose`, and `queue_mod` are the
five shared controls. `queue_mod` proposes work; it cannot apply files. The
built-in runner batches its proposals, then the host uses the captured Chat mode.
External MCP proposals always require explicit approval in Vector, even when
built-in Chat is set to Full profile access. There is no tool for granting a
permission mode, approving a request, executing a shell, reading arbitrary files,
restoring saves or changing the visible tab.

## Activity and validation

The UI reports fixed provider stages and actual tool start/completion events.
Short steps remain available in an expandable trail; elapsed time stops at the
run's end. Poll updates preserve the activity disclosure, focus and scroll.
Provider reasoning, raw prompts, arguments and token content are not activity.
Grok's native filesystem, terminal, skills and MCP tools remain disabled.

The regression suite covers natural completion after 30 tool rounds, whole-round
compaction, Stop after the former deadline, optional time/call limits,
malformed calls, partial cards, cancellation, provider contracts and MCP replay/
approval boundaries. Fixture browser QA covers active elapsed time, disclosure,
final answer/card, reload, profile isolation, external approval and narrow light
mode. The installed notarized build 35 also completed a real Grok Starship research
request: seven tools over 120 seconds, `stopReason: complete`, recommendations
and six referenced mod cards. Jobs, queues, actions and profile records matched
the pre-update backup. No install or gameplay qualification was performed.

See [MCP setup](mcp.md) for external clients and [the original capability sketch](agent-harness-capabilities.md)
for capabilities still deferred.
