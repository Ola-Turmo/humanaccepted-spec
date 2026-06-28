"""
gen_v1_1_vectors.py — generate the 4 v1.1 conformance vectors.

This script deterministically generates keys, builds the canonical payloads,
signs them with Ed25519, and writes vectors/v1/11-14_*.json + updates keys.json.

Usage (from repo root):
    python3 scripts/gen_v1_1_vectors.py

The vectors are deterministic — running this script twice produces byte-identical
output, so the vectors can be regenerated from source if needed.
"""

import json
import sys
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives import serialization

REPO_ROOT = Path(__file__).resolve().parent.parent
VECTORS_DIR = REPO_ROOT / "vectors" / "v1"


def canonical_bytes(obj):
    """Byte-exact canonical form, matching verify.py."""
    if obj is None:
        return b"null"
    if obj is True:
        return b"true"
    if obj is False:
        return b"false"
    if isinstance(obj, (int, float)):
        return json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    if isinstance(obj, str):
        return json.dumps(obj, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    if isinstance(obj, list):
        return b"[" + b",".join(canonical_bytes(x) for x in obj) + b"]"
    if isinstance(obj, dict):
        items = sorted([(k, v) for k, v in obj.items() if v is not None or k in obj], key=lambda kv: kv[0])
        body = b",".join(
            json.dumps(k, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
            + b":"
            + canonical_bytes(v)
            for k, v in items
        )
        return b"{" + body + b"}"
    raise TypeError(f"unsupported: {type(obj)}")


def make_receipt(kind, name, body, seed_hex):
    """Build a v1.1 receipt, sign it deterministically, return (receipt, pub_hex).
    The receipt is signed with `name` included as a regular field (matches the
    verifier, which canonicalises every key in the JSON)."""
    seed = bytes.fromhex(seed_hex)
    priv = Ed25519PrivateKey.from_private_bytes(seed)
    pub = priv.public_key()
    pub_raw = pub.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)

    full = {
        "name": name,
        "kind": kind,
        "version": 2,
        **body,
    }
    # Sign over the canonical bytes of (receipt minus the signatures block).
    sign_payload = {k: v for k, v in full.items() if k != "signatures"}
    canonical = canonical_bytes(sign_payload)
    sig = priv.sign(canonical)
    full["signatures"] = {
        "tenant_ed25519": "ed25519:" + sig.hex(),
        "cf_attestation": None,
    }
    return full, pub_raw.hex()


def main():
    # Vector 11: tool_call ok, with chain
    receipt_11, pub_11 = make_receipt(
        "tool_call",
        "11: tool_call ok — happy path with chain.prev=null",
        {
            "id": "rcp_V1100000000000000000000000",
            "issued_at": "2026-06-27T12:00:00.000Z",
            "tenant": {"id": "tn_TOOL001", "name": "Tool Call Corp", "domain": "tools.test"},
            "agent": {"id": "agt_main", "type": "openai:gpt-5.5", "run_id": "run_TOOL00000000000000000"},
            "tool": {
                "name": "send_email",
                "version": "1.2.0",
                "input_hash": "sha256:" + ("11" * 32),
                "input_ref": "r2://humanaccepted-payloads/tool-input-11.json",
                "output_hash": "sha256:" + ("22" * 32),
                "output_ref": "r2://humanaccepted-payloads/tool-output-11.json",
                "duration_ms": 142,
                "result": "ok",
            },
            "policy": {
                "policy_id": "pol_email_2026_06",
                "decision": "allow",
                "rule_hits": ["max_recipients<=50"],
            },
            "chain": {
                "prev": None,
                "run_id": "run_TOOL00000000000000000",
            },
        },
        seed_hex="11" * 32,
    )
    # Vector 12: tool_call error, with policy denial
    receipt_12, pub_12 = make_receipt(
        "tool_call",
        "12: tool_call error — denied by policy, chain links to vector 11",
        {
            "id": "rcp_V1200000000000000000000000",
            "issued_at": "2026-06-27T12:00:01.000Z",
            "tenant": {"id": "tn_TOOL002", "name": "Error Tool Corp", "domain": "errors.test"},
            "agent": {"id": "agt_main", "type": "anthropic:claude-sonnet-4.6", "run_id": "run_TOOL00000000000000001"},
            "tool": {
                "name": "delete_database",
                "version": "2.0.0",
                "input_hash": "sha256:" + ("33" * 32),
                "output_hash": "sha256:" + ("44" * 32),
                "duration_ms": 50,
                "result": "error",
            },
            "policy": {
                "policy_id": "pol_destructive_2026_06",
                "decision": "deny",
                "rule_hits": ["destructive_action_in_sandbox"],
            },
            "chain": {
                "prev": "rcp_V1100000000000000000000000",
                "run_id": "run_TOOL00000000000000001",
            },
        },
        seed_hex="12" * 32,
    )
    # Vector 13: sub_agent completed
    receipt_13, pub_13 = make_receipt(
        "sub_agent",
        "13: sub_agent completed — full chain, with tool_calls_count=4",
        {
            "id": "rcp_V1300000000000000000000000",
            "issued_at": "2026-06-27T12:00:02.000Z",
            "tenant": {"id": "tn_SUBAG001", "name": "Sub Agent Corp", "domain": "subs.test"},
            "parent": {"agent_id": "agt_main", "run_id": "run_SUB0000000000000000000"},
            "child": {
                "agent_id": "agt_researcher",
                "type": "anthropic:claude-sonnet-4.6",
                "task": "summarize the 3 articles",
                "started_at": "2026-06-27T12:00:01.500Z",
                "completed_at": "2026-06-27T12:00:01.950Z",
                "status": "completed",
                "result_hash": "sha256:" + ("55" * 32),
                "result_ref": "r2://humanaccepted-payloads/sub-result-13.json",
                "tool_calls_count": 4,
            },
            "chain": {
                "prev": None,
                "run_id": "run_SUB0000000000000000000",
            },
        },
        seed_hex="13" * 32,
    )
    # Vector 14: model_invocation
    receipt_14, pub_14 = make_receipt(
        "model_invocation",
        "14: model_invocation — full prompt + response + token counts",
        {
            "id": "rcp_V1400000000000000000000000",
            "issued_at": "2026-06-27T12:00:00.100Z",
            "tenant": {"id": "tn_MODEL01", "name": "Model Invocation Corp", "domain": "models.test"},
            "agent": {"id": "agt_main", "run_id": "run_MODEL000000000000000000"},
            "model": {
                "provider": "openai",
                "model": "gpt-5.5",
                "model_version": "gpt-5.5-2026-06-15",
                "prompt_hash": "sha256:" + ("66" * 32),
                "prompt_ref": "r2://humanaccepted-payloads/prompt-14.json",
                "response_hash": "sha256:" + ("77" * 32),
                "response_ref": "r2://humanaccepted-payloads/response-14.json",
                "input_tokens": 1240,
                "output_tokens": 380,
                "duration_ms": 2100,
            },
            "chain": {
                "prev": None,
                "run_id": "run_MODEL000000000000000000",
            },
        },
        seed_hex="14" * 32,
    )
    # Write vectors
    for i, (r, name) in enumerate([(receipt_11, "11_tool_call_ok.json"), (receipt_12, "12_tool_call_error.json"),
                                    (receipt_13, "13_sub_agent_completed.json"), (receipt_14, "14_model_invocation.json")]):
        path = VECTORS_DIR / name
        path.write_text(json.dumps(r, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"wrote {path}")

    # Update keys.json
    keys_path = VECTORS_DIR / "keys.json"
    keys = json.loads(keys_path.read_text(encoding="utf-8"))
    keys[receipt_11["name"]] = {"public_key_hex": pub_11, "algorithm": "ed25519"}
    keys[receipt_12["name"]] = {"public_key_hex": pub_12, "algorithm": "ed25519"}
    keys[receipt_13["name"]] = {"public_key_hex": pub_13, "algorithm": "ed25519"}
    keys[receipt_14["name"]] = {"public_key_hex": pub_14, "algorithm": "ed25519"}
    keys_path.write_text(json.dumps(keys, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"updated {keys_path}")


if __name__ == "__main__":
    main()