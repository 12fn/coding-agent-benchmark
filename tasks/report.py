"""Convert test runner output into the grader's one-line result."""
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET


def pytest_counts(scratch, output):
    try:
        root = ET.parse(scratch / "junit.xml").getroot()
    except (OSError, ET.ParseError):
        return 0, 0, 1
    passed = failed = errors = 0
    for case in root.iter("testcase"):
        failure = case.find("failure") is not None
        error = case.find("error") is not None or case.find("skipped") is not None
        failed += failure
        errors += error
        passed += not (failure or error)
    return passed, failed, errors


def node_counts(scratch, output):
    totals = dict(re.findall(r"^# (pass|fail|cancelled|skipped|todo) (\d+)$", output, re.MULTILINE))
    if not {"pass", "fail"} <= totals.keys():
        return 0, 0, 1
    errors = sum(int(totals.get(name, 0)) for name in ("cancelled", "skipped", "todo"))
    return int(totals["pass"]), int(totals["fail"]), errors


def go_counts(scratch, output):
    passed = failed = skipped = build_errors = 0
    failures_by_package = set()
    failed_packages = set()
    for line in output.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict):
            continue
        action, package = event.get("Action"), event.get("Package")
        if event.get("Test"):
            if action == "pass":
                passed += 1
            elif action == "fail":
                failed += 1
                failures_by_package.add(package)
            elif action == "skip":
                skipped += 1
        elif action == "fail":
            failed_packages.add(package)
        elif action == "build-fail":
            build_errors += 1
    package_errors = len(failed_packages - failures_by_package)
    return passed, failed, skipped + max(build_errors, package_errors)


def main():
    task, lang, status, directory = sys.argv[1:]
    scratch = Path(directory)
    output = (scratch / "output").read_text(errors="replace")
    count = {"python": pytest_counts, "typescript": node_counts, "go": go_counts}[lang]
    passed, failed, errors = count(scratch, output)
    if int(status) in {124, 137}:
        errors = max(errors, 1)
    elif status != "0" and not (failed or errors):
        errors = 1
    if not (passed or failed or errors):
        errors = 1
    print(json.dumps(dict(task=task, passed=passed, failed=failed, errors=errors,
                          ok=status == "0" and passed > 0 and failed == errors == 0)))


if __name__ == "__main__":
    main()
