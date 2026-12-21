"""Optional job declaration audit. No generation, routing, provider execution or runtime certification."""
import argparse
import json
from pathlib import Path

REGISTRY = Path(__file__).resolve().parents[1] / "references" / "capabilities.json"

def assess(job):
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))["capabilities"]
    if not isinstance(job, dict) or set(job) - {"requires", "bindings"}:
        raise ValueError("job must contain only requires and optional bindings")
    required, bindings = job.get("requires"), job.get("bindings", {})
    if (not isinstance(required, list) or not required or
        any(not isinstance(x, str) or not x.strip() for x in required) or
        len(set(required)) != len(required) or not isinstance(bindings, dict)):
        raise ValueError("requires must be a nonempty unique list of capability names; bindings an object")
    if set(bindings) - set(required):
        raise ValueError("binding for unrequested capability")
    results = {}
    for name in required:
        declared = registry.get(name)
        if not declared:
            results[name] = "BLOCKED_UNKNOWN"
        elif name in bindings:
            binding = bindings[name]
            if (not isinstance(binding, dict) or set(binding) != {"provider", "entrypoint", "evidence"} or
                any(not isinstance(v, str) or not v.strip() for v in binding.values())):
                results[name] = "BLOCKED_INCOMPLETE_BINDING"
            else:
                results[name] = "DECLARED_UNVERIFIED"
        elif declared["state"] == "bundled_tested":
            results[name] = "BUNDLED_TESTED_SCOPE_ONLY"
        else:
            results[name] = "BLOCKED_MISSING_PROVIDER"
    state = ("BLOCKED" if any(v.startswith("BLOCKED") for v in results.values())
             else "DECLARED_UNVERIFIED" if "DECLARED_UNVERIFIED" in results.values()
             else "ADAPTER_ONLY")
    return {"state": state, "execution_ready": False, "capabilities": results,
            "runtime": "NOT_TESTED", "visual": "NOT_TESTED"}

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("job", type=Path)
    args = p.parse_args()
    try:
        report = assess(json.loads(args.job.read_text(encoding="utf-8")))
    except (ValueError, OSError) as exc:
        p.exit(2, f"invalid declaration: {exc}\n")
    print(json.dumps(report, indent=2))
    return 1 if report["state"] == "BLOCKED" else 0

if __name__ == "__main__":
    raise SystemExit(main())
