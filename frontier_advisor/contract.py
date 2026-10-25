"""Strict response contract. Provider completion is separate from advice."""
import json

VERDICTS = ("APPROVED", "CHANGES_REQUIRED", "INSUFFICIENT_EVIDENCE")


def schema(artifact_hash):
    finding = {
        "type": "object", "additionalProperties": False,
        "properties": {key: {"type": "string"} for key in
                       ("severity", "claim", "evidence", "recommendation")},
        "required": ["severity", "claim", "evidence", "recommendation"],
    }
    finding["properties"]["severity"]["enum"] = ["high", "medium", "low"]
    return {
        "type": "object", "additionalProperties": False,
        "properties": {
            "artifact_hash": {"type": "string", "enum": [artifact_hash]},
            "verdict": {"type": "string", "enum": list(VERDICTS)},
            "summary": {"type": "string"},
            "findings": {"type": "array", "items": finding, "maxItems": 8},
            "limitations": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["artifact_hash", "verdict", "summary", "findings", "limitations"],
    }


def validate(value, artifact_hash):
    if not isinstance(value, dict) or set(value) != set(schema(artifact_hash)["required"]):
        raise ValueError("Response does not match the review contract")
    if value["artifact_hash"] != artifact_hash:
        raise ValueError("Response refers to a different artifact")
    if value["verdict"] not in VERDICTS:
        raise ValueError("Unknown verdict")
    if not isinstance(value["summary"], str) or not value["summary"].strip():
        raise ValueError("Missing summary")
    findings, limits = value["findings"], value["limitations"]
    if not isinstance(findings, list) or len(findings) > 8:
        raise ValueError("Expected at most 8 findings")
    if not isinstance(limits, list) or not all(isinstance(x, str) and x.strip() for x in limits):
        raise ValueError("Invalid limitations")
    for f in findings:
        if not isinstance(f, dict) or set(f) != {"severity", "claim", "evidence", "recommendation"}:
            raise ValueError("Invalid finding fields")
        if not all(isinstance(v, str) and v.strip() for v in f.values()):
            raise ValueError("Each finding needs concrete evidence and a recommendation")
        if f["severity"] not in ("high", "medium", "low"):
            raise ValueError("Invalid finding severity")
    if value["verdict"] == "CHANGES_REQUIRED" and not findings:
        raise ValueError("Changes required without a finding")
    if value["verdict"] == "APPROVED" and findings:
        raise ValueError("Approval contradicts outstanding findings")
    if value["verdict"] == "INSUFFICIENT_EVIDENCE" and not limits:
        raise ValueError("Insufficient evidence must explain what is missing")
    return value


def parse_json(text):
    # Accept one whole JSON fence, never fish an APPROVED substring out of narration.
    text = text.strip()
    if text.startswith("```json\n") and text.endswith("\n```"):
        text = text[8:-4]
    return json.loads(text)
