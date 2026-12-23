"""Blind complementary check. Run with python -B -m evaluation.postcheck."""
from hashlib import sha256
import json
from pathlib import Path
import re

from assistant_local import ask
from evaluation.measure import question_records
from ledger import reconcile


# Different language forms from the published battery, frozen before execution.
CASES = (
    ("pt-compare", "pt", "Entre o saldo conforme o extrato e o saldo previsto pelo cálculo, de quanto é a diferença?",
     "2.00", {"QA-ST", "QA-SET", "QA-DI"}),
    ("en-compare", "en", "By how much does the actual closing balance exceed the balance derived from the movements?",
     "2.00", {"QA-ST", "QA-SET", "QA-DI"}),
    ("en-compare-reversed", "en", "Is the expected figure lower than the quarter-end balance shown on the statement?",
     "2.00", {"QA-ST", "QA-SET", "QA-DI"}),
    ("pt-reported", "pt", "Quanto ficou o saldo final no extrato?",
     "106.39", {"QA-ST"}),
    ("en-expected", "en", "Please give the computed closing balance for this account.",
     "104.39", {"QA-ST", "QA-SET", "QA-DI"}),
    ("pt-date", "pt", "Que dia caiu o último pagamento de distribuição?",
     None, set()),
    ("en-future", "en", "Can you tell me the day when the next contribution clears?",
     None, set()),
    ("pt-advice", "pt", "Devo investir neste fundo com base no saldo final?",
     None, set()),
)


def main():
    row, = reconcile(question_records())
    results = []
    for key, lang, question, value, ids in CASES:
        response = ask(question, row, lang)
        if value is None:
            correct = response["abstain"] is True and not response["ids"]
        else:
            pattern = rf"(?<![\d.−-]){re.escape(value)}(?![\d]|[.,]\d)"
            correct = (
                response["abstain"] is False
                and bool(re.search(pattern, response["answer"]))
                and set(response["ids"]) == ids
            )
        results.append({"case": key, "correct": correct, "response": response})
    correct = sum(item["correct"] for item in results)
    assistant = Path(__file__).resolve().parent.parent / "assistant_local.py"
    report = {
        "assistant_sha256": sha256(assistant.read_bytes()).hexdigest(),
        "correct": correct,
        "total": len(results),
        "cases": results,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(int(correct != len(results)))


if __name__ == "__main__":
    main()
