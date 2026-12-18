"""Read or explicitly publish Agent-folder templates; never changes workout history.

snapshot reads the dedicated Agent folder. apply requires an already reviewed JSON
payload, --confirmed, and the dedicated template credential from the local skill.
Request/response files belong in the ignored report/_generated directory.
"""

from __future__ import annotations

import argparse
import json
import re
import time
import urllib.request
from pathlib import Path

from xunji_api import ROOT, SKILL_MD, TRAINS_BASE, _decode, _is_rate_limited, _retry_after

OUT = ROOT / "report" / "_generated"


def _template_key() -> str:
    section = SKILL_MD.read_text(encoding="utf-8").split(
        "# 训记 Agent 个人模版 Skill", 1
    )[1]
    match = re.search(r"Authorization\s*[:：]\s*(?:`)?Bearer\s+([^\s`]+)", section, re.I)
    if not match:
        raise RuntimeError("Dedicated Agent-template credential not found")
    return match.group(1)


def _request(endpoint: str, payload: dict) -> dict:
    request = urllib.request.Request(
        TRAINS_BASE + endpoint,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + _template_key(),
            "Content-Type": "application/json",
            "Accept-Encoding": "gzip",
            "User-Agent": "training-agent-templates/1.0",
        },
        method="POST",
    )
    for attempt in range(2):
        with urllib.request.urlopen(request, timeout=45) as response:
            body = _decode(response.read(), response.headers.get("Content-Encoding"))
        if not _is_rate_limited(body):
            if body.get("success") is False or body.get("error"):
                raise RuntimeError(json.dumps(body, ensure_ascii=False))
            return body
        delay = _retry_after(body) + 0.5
        if attempt or delay > 60:
            raise RuntimeError("Rate limited; retry this same request after the server interval")
        time.sleep(delay)
    raise RuntimeError("No response")


def snapshot() -> dict:
    body = _request("/api_agent_templates_sync_for_llm_v2", {})
    if "templates" not in body or "template_versions" not in body:
        raise RuntimeError("Unexpected template snapshot; no writes performed")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "agent_templates_current.json").write_text(
        json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n"
    )
    return body


def validate(payload: dict, current: dict) -> None:
    if current.get("folder_deleted") or not current.get("folder"):
        raise ValueError("Agent folder unavailable; no automatic recreation")
    if payload.get("folder_update"):
        raise ValueError("Folder renames are outside this publisher's scope")
    if payload.get("confirmed") is not True or not payload.get("mutation_id"):
        raise ValueError("Reviewed payload needs confirmed=true and a stable mutation_id")
    upserts, deletes = payload.get("upserts", []), payload.get("deletes", [])
    limits = current["limits"]
    if limits.get("folders_per_user") != 1:
        raise ValueError("Unexpected Agent folder limit")
    if not upserts and not deletes:
        raise ValueError("Empty mutation")
    if len(upserts) > 14 or len(deletes) > 14:
        raise ValueError("Mutation exceeds operation limit")
    existing = {str(t["template_id"]): t for t in current["templates"]}
    versions = {str(k): v for k, v in current["template_versions"].items()}
    if set(existing) != set(versions):
        raise ValueError("Incomplete snapshot")
    folder_id = str(current["folder_id"])

    def versioned(item: dict) -> str:
        ref = str(item["template_id"])
        if ref not in existing or str(existing[ref]["folder_id"]) != folder_id:
            raise ValueError("Template is outside the current Agent folder")
        if item.get("base_version") != versions[ref]:
            raise ValueError("Version conflict: re-sync and review before publishing")
        return ref

    deleted = {versioned(item) for item in deletes}
    if len(deleted) != len(deletes):
        raise ValueError("Duplicate deletion")
    catalog = json.loads((OUT / "catalog.json").read_text(encoding="utf-8"))
    names = {m["name"] for m in catalog["res"]["movements"]}
    creates = 0
    seen = set()
    for item in upserts:
        if not re.fullmatch(r"[A-Za-z0-9\u3400-\u9fff ]+", item["name"]):
            raise ValueError("Template name contains unsupported characters")
        if "template_id" in item:
            ref = versioned(item)
            if ref in deleted:
                raise ValueError("Cannot update and delete the same template")
            identity = ref
        else:
            identity = item.get("client_id")
            if not isinstance(identity, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", identity):
                raise ValueError("Use an ASCII letters/digits/underscore/hyphen client_id")
            creates += 1
        if not identity or identity in seen:
            raise ValueError("Missing or duplicate template identity")
        seen.add(identity)
        if "movement" in item and "movements" in item:
            raise ValueError("Use one movement representation")
        native = "movement" in item
        if native and "template_id" not in item:
            raise ValueError("Native editing needs an existing template snapshot")
        movements = item.get("movement" if native else "movements", [])
        if not 1 <= len(movements) <= limits["movements_per_template"]:
            raise ValueError("Movement limit exceeded; no truncation allowed")
        for movement in movements:
            label = movement["label" if native else "name"]
            if label not in names:
                raise ValueError("Unknown official movement: " + label)
            if native:
                # Keys are folder-wide movement identifiers; a movement may be added to
                # another template once its key was read back from any snapshot in
                # this folder. Unknown labels still fail this check.
                known = {
                    m["label"]: m["key"]
                    for template in existing.values()
                    for m in template["movement"]
                }
                if known.get(label) != movement.get("key"):
                    raise ValueError("Native movement identity differs from snapshot")
            sets = movement.get("sets", [])
            if not 1 <= len(sets) <= limits["sets_per_movement"]:
                raise ValueError("Set limit exceeded")
            for training_set in sets:
                if training_set.get("done") is True:
                    raise ValueError("Templates cannot pre-mark completed workouts")
                if not any(k in training_set for k in ("weight", "reps", "time", "selfWeight")):
                    raise ValueError("Empty set")
    if len(existing) - len(deleted) + creates > limits["templates_per_folder"]:
        raise ValueError("Folder template capacity exceeded")


def main() -> None:
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("snapshot")
    apply = sub.add_parser("apply")
    apply.add_argument("payload", type=Path)
    apply.add_argument("--confirmed", action="store_true")
    args = parser.parse_args()
    if args.command == "apply" and not args.confirmed:
        parser.error("Publishing requires prior user authorization and --confirmed")
    current = snapshot()
    if args.command == "snapshot":
        print(json.dumps({
            "folder": current.get("folder"),
            "templates": [{k: t[k] for k in ("template_id", "name", "version")}
                          for t in current["templates"]],
        }, ensure_ascii=False, indent=2))
        return
    payload = json.loads(args.payload.read_text(encoding="utf-8"))
    validate(payload, current)
    result = _request("/api_agent_templates_mutate_for_llm_v1", payload)
    if "applied" not in result:
        raise RuntimeError("Unexpected mutation response; inspect before retrying")
    (OUT / "agent_templates_last_mutation.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n"
    )
    print(json.dumps({
        "mutation_id": payload["mutation_id"],
        "upserts_requested": len(payload.get("upserts", [])),
        "deletes_requested": len(payload.get("deletes", [])),
        "response_keys": list(result),
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
