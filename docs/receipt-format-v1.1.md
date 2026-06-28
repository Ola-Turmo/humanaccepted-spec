# Receipt Format Spec — v1.1 (addendum)

> **Status:** Draft, 2026-06-27. v1.1 extends v1.0.0 with three new receipt kinds: `tool_call`, `sub_agent`, `model_invocation`. These receipts satisfy the **EU AI Act Article 12** automatic-event-recording obligation for high-risk AI systems. They use the **same canonical form, same Ed25519 signing scheme, and same verifier algorithm** as v1.0.0. Conformance with v1.0.0 is preserved (every v1.0.0 vector still verifies); v1.1 conformance requires the new vectors to verify as well.
>
> The v1.0.0 spec is unchanged. This document is additive.

## 1. Why v1.1 exists

The v1.0.0 spec proved that **a human approved a specific AI output**. That is one fact.

The EU AI Act Article 12 requires a different set of facts: **what did the AI system do, with what inputs, calling what tools, returning what outputs, under whose authority, in which order, at which moments**. An auditor reading a v1.0.0 receipt can prove approval; an auditor reading a v1.1 receipt bundle can prove **traceability of every step in the agent's run**.

v1.1 adds three new receipt kinds that record the runtime events Article 12 demands:

| Kind | What it proves |
|---|---|
| `tool_call` | An agent invoked a specific tool with specific inputs and got specific outputs |
| `sub_agent` | An agent delegated a task to a sub-agent and the sub-agent completed (or failed) |
| `model_invocation` | A specific model version was called with a specific prompt and produced a specific response |

A full v1.1 audit trail for an agent run is a **chain** of these receipts, content-addressed and ordered by `chain.prev`, all signed by the tenant's Ed25519 key.

## 2. The new `kind` discriminator

Every v1.1 receipt carries a top-level `kind` field:

```json
{ "kind": "tool_call", "version": 2, ... }
{ "kind": "sub_agent", "version": 2, ... }
{ "kind": "model_invocation", "version": 2, ... }
```

v1.0.0 receipts (the `accept` kind) **may omit** `kind` (defaults to `accept`) or set `kind: "accept"`. Conformance: a v1.0.0 verifier must accept both forms. A v1.1 verifier must additionally accept `kind ∈ {tool_call, sub_agent, model_invocation}`.

`version: 2` distinguishes v1.1 receipts from v1.0.0 receipts (`version: 1`). All v1.1 receipts use version `2` regardless of `kind`.

## 3. New receipt kinds — fields

### 3.1 `tool_call`

Proves an agent invoked a tool. Field set:

```json
{
  "kind": "tool_call",
  "version": 2,
  "id": "rcp_01HXY3K8M2Q9F4W7TA5V6BPE0N",
  "issued_at": "2026-06-27T12:00:00.000Z",
  "tenant": { "id": "tn_...", "name": "...", "domain": "..." },
  "agent": {
    "id": "agt_main",
    "type": "openai:gpt-5.5",
    "run_id": "run_01HXY..."
  },
  "tool": {
    "name": "send_email",
    "version": "1.2.0",
    "input_hash": "sha256:abc...",
    "input_ref": "r2://receipts/rcp_.../tool-input.json",
    "output_hash": "sha256:def...",
    "output_ref": "r2://receipts/rcp_.../tool-output.json",
    "duration_ms": 142,
    "result": "ok"   // "ok" | "error" | "timeout" | "denied"
  },
  "policy": {
    "policy_id": "pol_email_2026_06",
    "decision": "allow",  // "allow" | "deny" | "require_approval"
    "rule_hits": ["max_recipients<=50"]
  },
  "chain": {
    "prev": "rcp_01HXY3K8M2Q9PREV0000000000",
    "run_id": "run_01HXY..."
  },
  "signatures": {
    "tenant_ed25519": "ed25519:...",
    "cf_attestation": null
  }
}
```

Required fields: `kind`, `version`, `id`, `issued_at`, `tenant.{id,name,domain}`, `agent.{id,type,run_id}`, `tool.{name,input_hash,output_hash,duration_ms,result}`, `signatures.tenant_ed25519`.

Optional fields: `tool.{version,input_ref,output_ref}`, `policy.*`, `chain.*`.

### 3.2 `sub_agent`

Proves an agent delegated to a sub-agent. Field set:

```json
{
  "kind": "sub_agent",
  "version": 2,
  "id": "rcp_...",
  "issued_at": "2026-06-27T12:00:01.000Z",
  "tenant": { "id": "...", "name": "...", "domain": "..." },
  "parent": {
    "agent_id": "agt_main",
    "run_id": "run_01HXY..."
  },
  "child": {
    "agent_id": "agt_researcher",
    "type": "anthropic:claude-sonnet-4.6",
    "task": "summarize the 3 articles",
    "started_at": "2026-06-27T12:00:00.500Z",
    "completed_at": "2026-06-27T12:00:00.950Z",
    "status": "completed",  // "completed" | "failed" | "timeout" | "cancelled"
    "result_hash": "sha256:...",
    "result_ref": "r2://receipts/.../sub-result.json",
    "tool_calls_count": 4
  },
  "chain": {
    "prev": "rcp_01HXY3K8M2Q9PREV0000000000",
    "run_id": "run_01HXY..."
  },
  "signatures": {
    "tenant_ed25519": "ed25519:...",
    "cf_attestation": null
  }
}
```

### 3.3 `model_invocation`

Proves a specific model call. Field set:

```json
{
  "kind": "model_invocation",
  "version": 2,
  "id": "rcp_...",
  "issued_at": "2026-06-27T12:00:00.100Z",
  "tenant": { "id": "...", "name": "...", "domain": "..." },
  "agent": {
    "id": "agt_main",
    "run_id": "run_01HXY..."
  },
  "model": {
    "provider": "openai",
    "model": "gpt-5.5",
    "model_version": "gpt-5.5-2026-06-15",
    "prompt_hash": "sha256:...",
    "prompt_ref": "r2://receipts/.../prompt.json",
    "response_hash": "sha256:...",
    "response_ref": "r2://receipts/.../response.json",
    "input_tokens": 1240,
    "output_tokens": 380,
    "duration_ms": 2100
  },
  "chain": {
    "prev": "rcp_01HXY3K8M2Q9PREV0000000000",
    "run_id": "run_01HXY..."
  },
  "signatures": {
    "tenant_ed25519": "ed25519:...",
    "cf_attestation": null
  }
}
```

## 4. The chain — `chain.prev` and `chain.run_id`

Every v1.1 receipt optionally carries a `chain` block linking it to the previous receipt in the same agent run. **The chain is the Article 12 lineage proof**: any auditor can replay an agent run by walking `chain.prev` pointers from the last receipt.

`chain.run_id` groups all receipts from a single agent run. `chain.prev` is the previous receipt's `id` in the same run; for the first receipt in a run, `chain.prev` is `null`.

The chain is **tenant-scoped**: two different tenants can never collide on `chain.run_id`. The host product emits `chain.run_id` as `run_<crockford26>`.

## 5. Canonical form — unchanged

The canonical form is **byte-identical** to v1.0.0:

- recursive sort keys
- keep `null` values; drop only `undefined` / missing keys
- compact JSON (no whitespace)
- arrays preserve `undefined → null`

The only addition: `chain.prev` may be `null` (signed as the literal `null`, not omitted). The canonical form treats `null` as a present value.

## 6. Signing — unchanged

The signature is over the canonical payload with the `signatures` block removed. Same Ed25519 scheme. Same `tenant_ed25519` field. Same `ed25519:hex` encoding.

## 7. Verification — extended

A v1.1 verifier must:

1. Accept v1.0.0 receipts (all 10 existing vectors).
2. Accept v1.1 receipts with `kind ∈ {accept, tool_call, sub_agent, model_invocation}` and `version ∈ {1, 2}`.
3. Validate required fields per §3.
4. Reconstruct the canonical payload, verify the Ed25519 signature.
5. Optionally validate `chain` continuity if the caller provides a `run_id` to replay against.

A v1.0.0 verifier must continue to accept v1.0.0 receipts (backward compatibility). It will reject v1.1 receipts (unknown version `2`) — this is expected and not a bug. v1.1 deployments advertise both versions to clients that probe.

## 8. EU AI Act mapping (Article 12)

| Article 12 requirement | v1.1 receipt kind that satisfies it |
|---|---|
| Automatic recording of events over lifetime of system | All three kinds, append-only |
| Traceability | `chain.prev` chain + `chain.run_id` grouping |
| Risk identification | `tool.result` + `sub_agent.status` + `model_invocation` facts |
| Post-market monitoring data | All three — queryable by `agent.run_id` |
| Operational monitoring by deployers | All three — queryable by `tenant.id` + `issued_at` range |
| Tamper-evidence (Arts. 19, 26) | Same Ed25519 content-addressed scheme as v1.0.0 |

## 9. Versioning

- **v1.0.0** — `accept` kind only, `version: 1`. Stable.
- **v1.1** — adds `tool_call`, `sub_agent`, `model_invocation` kinds. `version: 2` for all kinds.
- The host product (`HumanAccepted`) accepts both v1.0.0 (`/v1/accept`) and v1.1 (`/v1/tool-call`, `/v1/sub-agent`, `/v1/model-invocation`) on the same endpoint.

## 10. Conformance vectors (v1.1)

4 new vectors in `vectors/v1/`:

- `11_tool_call_ok.json` — happy-path `tool_call` with chain.prev set
- `12_tool_call_error.json` — `tool_call` with `result: "error"` and policy decision
- `13_sub_agent_completed.json` — `sub_agent` with full chain
- `14_model_invocation.json` — `model_invocation` with prompt + response hashes

The conformance test runner (`verifier/python/test_vectors.py`, `verifier/typescript/test_vectors.ts`) automatically picks up all `*.json` in `vectors/v1/`. v1.1 conformance = all 14 vectors pass.

## 11. License

Same as v1.0.0: Apache-2.0 on code, CC-BY-4.0 on prose.