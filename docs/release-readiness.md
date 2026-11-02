# First tester release

Status reviewed November 2, 2026. Target: a macOS 0.1 tester release. The source
repository remains private. This document does not authorize publication or
changing its visibility.

## Distribution work before handing a build to testers

1. Make the runtime portable. The current bundle records a build-machine Python
   executable in runtime.plist and discovers CKAN separately. Bundle a pinned,
   redistributable Python 3.11+ runtime (the bridge uses tomllib), or provide a clear prerequisite installer;
   define the supported CKAN version and first-run detection. Do not ship this
   Mac's user state, API keys, game files, downloaded mods or Steam helper cache.
2. Build for the declared macOS/CPU targets. Current packaging targets the build
   machine architecture and macOS 14+. Windows is not supported yet.
3. Sign with Developer ID and hardened runtime, notarize and staple the artifact,
   then test a quarantined download on another Mac/account. The installed alpha
   is ad-hoc signed. A valid local Developer ID identity exists, but notarization
   access and an exported distributable have not been verified.
4. Exercise a fresh install: detect/import KSP, create an isolated profile,
   install a representative dependency-heavy mod, launch, stop/cancel an install,
   recover from failure, restart during progress and restore/delete an archived
   disposable profile. Existing owner launch success is evidence for that launch
   path, not broad mod gameplay or clean-machine qualification.
5. Package a versioned ZIP/DMG with checksums, prerequisites, known limitations,
   third-party notices and a short description of what AI sends to its provider.
   Verify rights before redistributing new runtimes/helpers/artwork. Run the
   existing test suite and inspect the final packaged contents.
6. Distribute to a small tester group first. A release in this private source
   repo is visible only to authorized collaborators; a public binary download
   needs a separately approved distribution destination. Source privacy can
   remain unchanged. Add upgrade/rollback testing before wider distribution.

## AI providers

Implemented API presets: OpenAI, OpenRouter, Anthropic, Google Gemini, xAI/Grok,
DeepSeek, Mistral, Groq, Together AI, Fireworks AI and Cerebras, plus custom
OpenAI-compatible hosted/local endpoints. Text and function-calling models only;
provider support is not a promise that every model or enterprise auth scheme
works. AWS Bedrock/Vertex IAM and Azure-specific authentication are not adapters
in this increment. Custom endpoints use bearer-key Chat Completions, without
arbitrary headers or API-version query parameters.

Contract tests cover protocol translation, tool results, vendor reasoning/
signature round trips, private settings and credential-bound endpoints. New
providers have not all been tested against paid live accounts. Existing owner
connection configuration is preserved, not replaced by fixture credentials.

Reference contracts:
[Claude Messages](https://platform.claude.com/docs/en/api/messages/create),
[Gemini OpenAI compatibility](https://ai.google.dev/gemini-api/docs/openai/),
[xAI Chat Completions](https://docs.x.ai/developers/rest-api-reference/inference/chat-completions),
[DeepSeek](https://api-docs.deepseek.com/),
[Mistral](https://docs.mistral.ai/api/endpoint/chat),
[Groq](https://console.groq.com/docs/openai),
[Together](https://docs.together.ai/docs/inference/openai-compatibility),
[Fireworks](https://docs.fireworks.ai/tools-sdks/openai-compatibility),
[Cerebras](https://inference-docs.cerebras.ai/resources/openai).

## Subscription sign-in is separate work

**ChatGPT:** OpenAI now documents direct Sign in with ChatGPT and optional
ChatGPT-plan usage. Its quickstart limits commercial sign-in to selected trial
partners; plan usage is available to open-source partners and selected private
clients. Vector is private: eligibility/registration must be established before
promising a working public sign-in. Do not make the repo public or identify it
as open source to bypass that prerequisite. A provider-owned PKCE browser flow,
validated identity, protected token storage, refresh/revoke, model discovery and
usage display belong in the connection adapter, with the existing host tools and
permissions retained. Codex app-server is another documented integration surface;
its built-in coding tools must not inherit broad filesystem/shell authority.

[Sign-in quickstart](https://developers.openai.com/siwc/quickstart),
[Codex app-server](https://developers.openai.com/codex/app-server).

**Grok:** Grok Build documents browser OAuth and ACP (`grok agent stdio`) for
integration into other apps. That is different from reusing browser cookies or
treating a grok.com session as a general API key. Grok documents a shared weekly
subscription allowance including Build. An adapter still needs verified login,
model access/usage attribution, interruption, expiry, isolated configuration and
explicit denial of unwanted built-in tools. Keep “Grok subscription” distinct
from “Grok API key”; API access alone does not establish subscription billing.
Build 32 implements a browser connection/cancel/logout adapter using the installed
Grok Build 1.0.41 client in an isolated private GROK_HOME. It strips inherited API
keys, disables compatibility discovery/managed MCPs/telemetry, and supplies a
tool-free profile with no skills, hooks or MCP servers. Reverse filesystem and
terminal requests are denied. Structured text/tool proposals feed Vector's
existing bounded harness; subscription mode never falls back to API billing.
Connect requests are idempotent; a cross-process lease prevents concurrent auth,
logout and inference. Browser authorization URLs are held only in worker memory.
Build 33 fixes the five-minute callback cutoff and shows a ten-minute deadline,
expired-link removal and a fresh-connection action. Provider-created housekeeping
and official-marketplace metadata are recognized; Vector normalizes its private
config to empty marketplace sources before starting the client. The curated
profile seeds a question registration to satisfy the client's nonempty-declaration
check, then denies that registration before dispatch, producing an empty effective
toolset. Filesystem/terminal tools are never registered.

Owner browser authorization and cached-session reuse after a server update/reload
are now verified. A real Grok 4.6 reply succeeded, followed by an in-app catalog
search returning a Scatterer card without tab changes. Its effects were empty;
stored game jobs, manual queues and chat actions matched the pre-test backup.
164 Python and 73 Node checks pass. Access-token expiry/refresh, remote revocation,
usage metering and clean-machine qualification remain unverified. This is not a
bundled or generally qualified distribution of the Grok client.

[Grok Build](https://docs.x.ai/build/overview),
[ACP/headless integration](https://docs.x.ai/build/cli/headless-scripting),
[Grok usage](https://docs.x.ai/grok/faq).
