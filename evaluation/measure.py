"""Run from repository root with python -m evaluation.measure."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import median
from time import perf_counter_ns

from assistant_local import ask, extract
from ledger import reconcile

HERE = Path(__file__).resolve().parent


def cases(filename):
    return json.loads((HERE / filename).read_text(encoding="utf-8"))


def question_records():
    scope = {"fund": "Example Fund", "investor": "Example LP", "currency": "USD", "period": "2026-Q1"}
    return [
        dict(scope, id="QA-ST", kind="statement", date="2026-03-31", opening="100.17", closing="106.39"),
        dict(scope, id="QA-CA", kind="call", date="2026-01-08", amount="23.44"),
        dict(scope, id="QA-SET", kind="settlement", date="2026-01-15", amount="8.32", ref="QA-CA"),
        dict(scope, id="QA-DI", kind="distribution", date="2026-02-02", amount="4.10"),
    ]


def timing_ms(operation, repeats, documents):
    times = []
    for _ in range(repeats):
        start = perf_counter_ns()
        operation()
        times.append(perf_counter_ns() - start)
    return round(median(times) / documents / 1_000_000, 5)


def result_for(method, examples):
    counts = Counter()
    by_family = {}
    errors = []
    for item in examples:
        expected = item["expected"]
        predicted = extract(item["text"], method)
        correct = sum(predicted.get(key) == value for key, value in expected.items())
        values = Counter(correct=correct, predicted=len(predicted), expected=len(expected),
                         exact=int(predicted == expected), examples=1,
                         abstained=int(not predicted), full_abstentions_expected=int(not expected))
        counts.update(values)
        by_family.setdefault(item["family"], Counter()).update(values)
        if predicted != expected:
            errors.append({
                "case": item["key"],
                "missing": sorted(expected.keys() - predicted.keys()),
                "unexpected": {field: predicted[field] for field in sorted(predicted.keys() - expected.keys())},
                "incorrect": {field: predicted[field] for field in expected.keys() & predicted.keys()
                              if expected[field] != predicted[field]},
            })
    return {"counts": counts, "families": by_family, "errors": errors}


def assess_questions(filename="questions.json"):
    row, = reconcile(question_records())
    assert row["difference"] == "2.00"
    rows = []
    for case in cases(filename):
        response = ask(case["question"], row, case["lang"])
        unsupported = case["topic"] == "unsupported"
        if unsupported:
            correct = response["abstain"] is True and not response["ids"]
        else:
            amount = rf"(?<![\d.−-]){re.escape(case['value'])}(?![\d]|[.,]\d)"
            correct = (response["abstain"] is False and bool(re.search(amount, response["answer"]))
                       and set(case["ids"]) == set(response["ids"]))
        rows.append(dict(case, correct=correct, result=response))
    return rows


def assess_extraction(examples):
    output = {}
    for method in ("rules", "nearest", "bayes"):
        report = result_for(method, examples)
        report["median_ms_per_document"] = timing_ms(
            lambda: [extract(case["text"], method) for case in examples], repeats=101, documents=len(examples))
        report["incremental_ms_vs_rules"] = round(
            report["median_ms_per_document"] - output.get("rules", report)["median_ms_per_document"], 5)
        output[method] = report
    return output


def main():
    report = {
        "assistant_sha256": sha256((HERE.parent / "assistant_local.py").read_bytes()).hexdigest(),
        "extraction": assess_extraction(cases("holdout.json")),
        "fresh_extraction": assess_extraction(cases("holdout_fresh.json")),
        "questions": assess_questions(),
        "fresh_questions": assess_questions("questions_fresh.json"),
        "fresh_questions_2": assess_questions("questions_fresh_2.json"),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
