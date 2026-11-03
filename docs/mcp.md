# Vector MCP controls

Vector's MCP stdio adapter exposes the same registered mod controls used by the
built-in agent. It does not require Vector's AI connection: an external client
uses its own model. Keep Vector running on the same computer.

## Start

With the installed build 35 app, use its bundled Python and isolated bootstrap:

```sh
"/Applications/Vector.app/Contents/Resources/runtime/python/bin/python3.14" -I -B "/Applications/Vector.app/Contents/Resources/bootstrap.py" --mcp --port 8908
```

Adjust the installation path if Vector is in your user Applications folder.
A generic client configuration is:

```json
{
  "mcpServers": {
    "vector": {
      "command": "/Applications/Vector.app/Contents/Resources/runtime/python/bin/python3.14",
      "args": ["-I", "-B", "/Applications/Vector.app/Contents/Resources/bootstrap.py", "--mcp", "--port", "8908"]
    }
  }
}
```

Client configuration formats vary. The server uses newline-delimited JSON-RPC
[stdio](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)
and the standard [tools contract](https://modelcontextprotocol.io/specification/2025-11-25/server/tools).
No output other than protocol messages goes to stdout. It connects only to the
selected loopback port; it does not open another network listener. Source users
can run `python3 -B -m kerbal.mcp --port 8908` instead.

## Canonical tools

| Tool | Arguments / result |
| --- | --- |
| `vector_profiles` | No arguments; profile IDs/names/setup state, without paths or AI settings |
| `vector_search_mods` | `profile`, `query`, `category`; bounded catalog matches |
| `vector_inspect_mod` | `profile`, `id`; release summary and requirements |
| `vector_installed_mods` | `profile`; bounded managed inventory |
| `vector_diagnose` | `profile`; check summaries, without raw logs |
| `vector_queue_mod` | `profile`, `id`, `action` (`install`/`remove`), `version` (string/null), stable `requestId`; proposal receipt |
| `vector_actions` | `profile`; observe proposal statuses, never approve/apply |

Profiles are explicit. External tools never change the selected profile or tab.
Six earlier `ksp_*` readers remain available for compatibility; prefer `vector_*`
for the new bounded interface. Legacy readers retain their richer local-manager
output, including filesystem diagnostics where applicable.

## Proposal lifecycle

Reuse a `requestId` only when retrying exactly the same proposal. A changed
payload or profile with the same ID is rejected. CKAN resolves the proposal and
Vector shows an **External agent** permission card in Chat. The UI discovers it
while idle. External proposals require Allow once in Vector regardless of the
built-in Chat mode; MCP cannot supply an authority flag or approve itself.

Poll `vector_actions` for `awaiting_approval`, `completed`, `declined`, `failed`,
or other actual states. Only `completed` with `verified: true` establishes that
Vector applied and checked the operation. A proposal receipt is not installation.
The user's manual mod queue is separate and is preserved.

The real stdio -> loopback -> registry -> CKAN-preview -> UI-card path was
exercised using disposable fixture profiles. The card was declined and no game
files were installed. Specific third-party client applications have not been
configured or qualified by that protocol check.
