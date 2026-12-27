"""Offline attribution checks for DeepResearch-style report histories."""

import argparse
import json
import sys
from pathlib import Path


def expect(obj, key, kind, context):
    if not isinstance(obj, dict) or type(obj.get(key)) is not kind:
        raise ValueError(f"{context}.{key} must be {kind.__name__}")
    return obj[key]


def audit(trace):
    sources = expect(trace, "sources", list, "trace")
    snippets = [
        expect(s, "snippet", str, f"source[{i}]") for i, s in enumerate(sources, 1)
    ]
    history = expect(trace, "history", list, "trace")
    if not history:
        raise ValueError("empty history")
    visible = total = accepted = 0
    issues = []
    for step, record in enumerate(history, 1):
        at = f"round[{step}]"
        added = expect(record, "added", int, at)
        if added < 0 or visible + added > len(sources):
            raise ValueError(f"{at}.added contradicts the source list")
        visible += added
        draft = expect(record, "draft", dict, at)
        rows = expect(draft, "findings", list, at + ".draft")
        for index, finding in enumerate(rows, 1):
            path = f"{at}.finding[{index}]"
            evidence = expect(finding, "evidence", list, path)
            total += 1
            before = len(issues)
            if not evidence:
                issues.append(dict(round=step, finding=index, code="missing_evidence"))
            for number, entry in enumerate(evidence, 1):
                loc = f"{path}.evidence[{number}]"
                source = expect(entry, "source", int, loc)
                quote = expect(entry, "quote", str, loc)
                if not 1 <= source <= len(snippets):
                    code = "invalid_source"
                elif source > visible:
                    code = "future_source"
                elif not quote.strip():
                    code = "empty_quote"
                elif quote not in snippets[source - 1]:
                    code = "quote_mismatch"
                else:
                    continue
                # Do not copy potentially sensitive source text into CI logs.
                issues.append(
                    dict(
                        round=step,
                        finding=index,
                        evidence=number,
                        source=source,
                        code=code,
                    )
                )
            if len(issues) == before:
                accepted += 1
    if visible != len(snippets):
        raise ValueError("sum of added counts differs from source count")
    if not total:
        issues.append(dict(code="no_findings"))
    return dict(rounds=len(history), findings=total, attributed=accepted, issues=issues)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    args = parser.parse_args()
    try:
        result = audit(json.loads(args.trace.read_text(encoding="utf-8")))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(bool(result["issues"]))


if __name__ == "__main__":
    sys.exit(main())
