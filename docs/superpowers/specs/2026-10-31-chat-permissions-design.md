# Chat permissions and inline approvals

Josiah requested a permission picker in the chat composer and small in-conversation permission requests, replacing Chat's manual queue → resolve → review → Apply choreography. He confirmed that Full access may automatically apply CKAN-validated installs/removals in the selected profile; saves, credentials and unrelated files remain outside scope.

## Interaction and policy

- **Ask for approval** (default): searches/inspection run normally; a resolved mod change appears beside its conversation turn with Allow once / Decline and expandable exact changes, dependencies, versions and download size.
- **Approve for me**: automatically apply validated new-mod additions. Existing-mod changes and removals ask first.
- **Full profile access**: automatically apply validated mod installs/removals within this profile. Validation and recovery cannot be overridden by the mode.
- Persist policy per profile, server-side. Mode selection is a trusted user control, never a model tool. New runs capture the mode; later upgrades cannot retroactively authorize old work. Downgrades prevent unstarted automatic mutations.
- Requests/cards persist across reload and keep explicit resolving, awaiting approval, applying, completed, declined, failed/interrupted states. Duplicate clicks/reconnects never repeat an operation.
- Later user steering: manual Install is one click for ordinary additions/dependencies, with exceptional changes asking inline beside the mod. Remove the top Review changes button. Both flows use separate validated batches and never adopt old queued requests; preserve the old queue for explicit cleanup/migration.

## Approach

Extend the existing typed-tool loop, SQLite records and CKAN job engine. This is the only approach that preserves the existing recovery/fingerprint/confirmation checks without duplicating an installer. A visual-only picker would misrepresent its authority; an agent-framework or shell integration would add migration and wider powers without helping this flow.

Add a ChatActions coordinator for policies and durable action records. Assistant queue_mod calls inside Conversations collect a run-owned batch; after the provider turn, resolve it through Engine.plan with an explicit batch. The coordinator evaluates the resolved changes and policy. User approval or an eligible automatic policy authorizes Engine.apply for this exact action/plan; repeat authorization at the execution boundary. The engine keeps its file/catalog fingerprint, target coverage, disk reserve, running-game, exact CKAN confirmation and post-install checks.

The highest mode grants no shell, arbitrary-file access, account authentication, source-install mutation, save transfer, profile deletion, restoration or launch capability. Unsupported targets remain blocked. Existing model/provider and Steam authentication stay unchanged.

## Reliability

Persist action identity before starting work; tag engine jobs with that identity so an interrupted submit can reconcile without replay. Claim approval atomically and bind it to one profile and immutable batch. Old plans fail if the profile/catalog changes. Declining does not alter other pending work. Stop cancels the coordinator's own job where possible and uses the engine's existing recovery behavior. Never wait for user approval while holding provider or operation locks.

Use a compact permission chip below the input, matching the existing custom menu and motion. Render cards from trusted backend state within the transcript, not model-authored HTML. Show completion or failure in the same card. Do not claim gameplay compatibility from CKAN metadata.

## Builder choices

The middle mode's additions-only rule and separate manual queue are implementation choices to keep its scope understandable. A new chat action is one same-kind batch (installs or removals), matching CKAN's existing engine constraint. Mixed batches remain unsupported in this increment. Keep Ask as the deployed default; tests use isolated files/provider fixtures and never enable automatic access for an existing user profile.

## Added storage finding
Josiah asked about a reported51GB. Read-only APFS extended-attribute auditing confirmed shared clone families across bases/profiles/recovery points; clone-aware approximation is12.2GB including two game versions, about220MB private allocations, and2.4MB app. This is an estimate excluding metadata and possibly divergent shared extents, not guaranteed reclaimability. No user files were deleted. Keep profile/save/recovery preservation unchanged.
