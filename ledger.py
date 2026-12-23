"""Reconcile synthetic capital accounts by fund, investor, currency and quarter."""

from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Context, Decimal, localcontext
import re

from engine import ZERO, quarter_end, quarter_of, read_amount, read_date


LABELS = {
    "balance_difference": ("Saldo final diverge", "Closing balance differs"),
    "opening_discontinuity": ("Saldo inicial diverge do saldo final anterior", "Opening differs from prior closing"),
    "period_gap": ("Há trimestre intermediário ausente", "An intervening quarter is missing"),
    "statement_missing": ("Extrato ausente", "Missing statement"),
    "statement_multiple": ("Mais de um extrato para a conta no trimestre", "Multiple statements for the account this quarter"),
    "possible_duplicate": ("Possível duplicata com outro ID", "Possible duplicate with a different ID"),
    "manifest_missing": ("Movimento esperado no manifesto está ausente", "Movement listed in the manifest is missing"),
    "manifest_mismatch": ("ID do manifesto pertence a outro contexto", "Manifest ID belongs to another context"),
    "call_pending": ("Chamada sem pagamento identificado", "Call has no identified payment"),
    "call_partial": ("Chamada paga parcialmente", "Call has been partially paid"),
    "call_overpaid": ("Pagamentos vinculados excedem a chamada", "Linked payments exceed the call"),
    "settlement_unlinked": ("Pagamento sem chamada identificada", "Payment has no identified call"),
    "settlement_account_mismatch": ("Pagamento e chamada pertencem a contas diferentes", "Payment and call belong to different accounts"),
    "settlement_before_call": ("Pagamento anterior à data da chamada", "Payment predates the call"),
    "commitment_exceeded": ("Chamadas acumuladas excedem o compromisso", "Cumulative calls exceed commitment"),
    "prior_called_discontinuity": ("Chamadas anteriores divergem do acumulado anterior", "Prior calls differ from the prior quarter's cumulative calls"),
    "commitment_changed": ("Compromisso do extrato mudou desde o trimestre anterior", "The statement commitment changed from the prior quarter"),
    "hypothesis_outstanding": ("Hipótese a verificar: a diferença coincide com valor em aberto", "Check whether the difference reflects an outstanding amount"),
    "hypothesis_distribution": ("Hipótese a verificar: a diferença coincide com distribuição", "Check whether the difference reflects a distribution"),
    "hypothesis_call_payment": ("Hipótese a verificar: a diferença coincide com pagamento de chamada", "Check whether the difference reflects a call payment"),
    "hypothesis_fees": ("Hipótese a verificar: a diferença coincide com taxas ou despesas", "Check whether the difference reflects fees or expenses"),
    "hypothesis_duplicate": ("Hipótese a verificar: a diferença coincide com possível duplicata", "Check whether the difference reflects a possible duplicate"),
}

COMMON = ("id", "kind", "fund", "investor", "currency", "period", "date")
REQUIRED = {
    "statement": ("opening", "closing"),
    "call": ("amount",),
    "distribution": ("amount",),
    "settlement": ("amount", "ref"),
}
COMPONENTS = ("adjustments", "fees", "expenses", "gains", "losses")
OPTIONAL_AMOUNTS = (*COMPONENTS, "commitment", "prior_called")
STATEMENT_OPTIONAL = (*OPTIONAL_AMOUNTS, "expected_ids")
METADATA = ("source", "page", "text", "confidence", "preview")
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}")
MAX_RECORDS = 5_000


def _manifest(value):
    return tuple(item.strip() for item in value.split(",")) if value else ()


def validate(record: dict) -> dict:
    """Check the record shape without changing its fields or including them in errors."""
    if not isinstance(record, dict) or not isinstance(record.get("kind"), str):
        raise ValueError("Invalid record")
    kind = record["kind"]
    if kind not in REQUIRED:
        raise ValueError("Invalid record kind")
    required = set(COMMON + REQUIRED[kind])
    optional = set(METADATA)
    if kind == "statement":
        optional.update(STATEMENT_OPTIONAL)
    if required - record.keys() or record.keys() - required - optional:
        raise ValueError("Missing or unexpected record fields")
    for name in record.keys() - {"confidence", "preview"}:
        if not isinstance(record[name], str):
            raise ValueError(f"{name}: expected text")

    for name in ("id", "ref"):
        if name in record and not ID.fullmatch(record[name]):
            raise ValueError(f"{name}: invalid identifier")
    for name in ("fund", "investor"):
        value = record[name]
        if not value or len(value) > 120 or value != value.strip() or not value.isprintable():
            raise ValueError(f"{name}: invalid account name")
    if record["currency"] not in {"USD", "EUR", "BRL"}:
        raise ValueError("Invalid currency code")
    period = record["period"]
    if not re.fullmatch(r"20[0-9]{2}-Q[1-4]", period):
        raise ValueError("Invalid quarter")
    day = read_date(record["date"], "date")
    if quarter_of(day) != period or (kind == "statement" and day != quarter_end(period)):
        raise ValueError("Event date does not match its quarter")

    if kind == "statement":
        for name in ("opening", "closing", *OPTIONAL_AMOUNTS):
            if record.get(name) == "" and name in OPTIONAL_AMOUNTS:
                continue
            if name in record:
                amount = read_amount(record[name], name)
                if name not in {"opening", "closing", "adjustments"} and amount < ZERO:
                    raise ValueError(f"{name}: expected nonnegative amount")
        raw_manifest = record.get("expected_ids", "")
        if len(raw_manifest) > 8_192:
            raise ValueError("Manifest exceeds the size limit")
        manifest = _manifest(raw_manifest)
        if len(set(manifest)) != len(manifest) or any(not ID.fullmatch(item) for item in manifest):
            raise ValueError("Invalid manifest identifiers")
    elif read_amount(record["amount"], "amount") <= ZERO:
        raise ValueError("Movement amount must be positive")

    for name, limit in (("source", 500), ("page", 120), ("text", 12_000)):
        if len(record.get(name, "")) > limit:
            raise ValueError(f"{name}: exceeds the size limit")
    if "confidence" in record:
        confidence = record["confidence"]
        if not isinstance(confidence, dict) or any(
            key not in (required | optional) - set(METADATA)
            or value not in ("high", "medium", "low")
            for key, value in confidence.items()
        ):
            raise ValueError("Invalid field confidence")
    if "preview" in record:
        preview = record["preview"]
        if not isinstance(preview, bytes) or len(preview) > 8_388_608 or not preview.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("Invalid preview")
    return record


def _account(record):
    return record["fund"], record["investor"], record["currency"]


def _quarter_index(period):
    return 4 * int(period[:4]) + int(period[-1])


def _amount(record, field_name):
    value = record.get(field_name)
    return Decimal(value) if value else None


def _fingerprint(record):
    values = REQUIRED[record["kind"]]
    if record["kind"] == "statement":
        values = (*values, *STATEMENT_OPTIONAL)
    return (record["kind"], record["date"], *(record.get(key, "") for key in values))


@dataclass
class Call:
    notice: dict
    amount: Decimal
    paid: Decimal = ZERO
    settlements: list[dict] = field(default_factory=list)

    @property
    def remaining(self):
        return max(self.amount - self.paid, ZERO)


def _source(record):
    evidence = {key: value for key, value in record.items() if key != "preview"}
    if "confidence" in evidence:
        evidence["confidence"] = evidence["confidence"].copy()
    return evidence


def _render(amount):
    return "" if amount is None else format(amount, ".2f")


def _manifest_alerts(statements, period, account, by_id, alerts):
    for statement in statements:
        for identifier in _manifest(statement.get("expected_ids", "")):
            expected = by_id.get(identifier)
            if expected is None:
                alerts.add("manifest_missing")
            elif expected["kind"] == "statement" or _account(expected) != account or expected["period"] != period:
                alerts.add("manifest_mismatch")


def _add_hypotheses(alerts, difference, calls_paid, distributions, outstanding, components, duplicates):
    if difference > ZERO and difference == outstanding:
        alerts.add("hypothesis_outstanding")
    if difference == distributions:
        alerts.add("hypothesis_distribution")
    if difference == -calls_paid:
        alerts.add("hypothesis_call_payment")
    if difference in (components["fees"], components["expenses"], components["fees"] + components["expenses"]):
        alerts.add("hypothesis_fees")
    for record in duplicates:
        if record["kind"] == "settlement" and difference == -Decimal(record["amount"]):
            alerts.add("hypothesis_duplicate")
        elif record["kind"] == "distribution" and difference == Decimal(record["amount"]):
            alerts.add("hypothesis_duplicate")


def _reconcile_account(account, quarters, by_id):
    previous_period = None
    previous_statement = None
    previous_called = None
    calls = {}
    pending = {}
    duplicate_ids = set()
    called_basis = {}

    for period, records in sorted(quarters.items()):
        alerts = set()
        evidence = {record["id"]: record for record in records}
        fingerprints = defaultdict(list)
        statements = []
        settlements = []
        distributions = ZERO
        new_called = ZERO

        for record in records:
            fingerprints[_fingerprint(record)].append(record)
            kind = record["kind"]
            if kind == "statement":
                statements.append(record)
            elif kind == "call":
                call = Call(record, Decimal(record["amount"]))
                calls[record["id"]] = call
                pending[record["id"]] = call
                new_called += call.amount
            elif kind == "settlement":
                settlements.append(record)
            else:
                distributions += Decimal(record["amount"])

        duplicates = [record for group in fingerprints.values() if len(group) > 1 for record in group]
        duplicate_ids.update(record["id"] for record in duplicates)
        if duplicates:
            alerts.add("possible_duplicate")
        if len(statements) != 1:
            alerts.add("statement_multiple" if statements else "statement_missing")

        _manifest_alerts(statements, period, account, by_id, alerts)
        paid = ZERO
        for settlement in sorted(settlements, key=lambda record: (record["date"], record["id"])):
            amount = Decimal(settlement["amount"])
            paid += amount
            reference = by_id.get(settlement["ref"])
            if reference is None or reference["kind"] != "call":
                alerts.add("settlement_unlinked")
                continue
            if _account(reference) != account:
                alerts.add("settlement_account_mismatch")
                continue
            evidence[reference["id"]] = reference
            if settlement["date"] < reference["date"]:
                alerts.add("settlement_before_call")
                continue
            call = calls[reference["id"]]
            call.paid += amount
            call.settlements.append(settlement)
            evidence.update((record["id"], record) for record in call.settlements)
            if call.paid > call.amount:
                alerts.add("call_overpaid")
            if call.remaining == ZERO:
                pending.pop(reference["id"], None)

        outstanding = ZERO
        for identifier, call in pending.items():
            outstanding += call.remaining
            alerts.add("call_partial" if call.paid else "call_pending")
            evidence[identifier] = call.notice
            evidence.update((record["id"], record) for record in call.settlements)

        statement = statements[0] if len(statements) == 1 else {}
        opening = _amount(statement, "opening")
        closing = _amount(statement, "closing")
        commitment = _amount(statement, "commitment")
        prior_called = _amount(statement, "prior_called")
        contiguous = previous_period is not None and _quarter_index(period) == _quarter_index(previous_period) + 1

        if previous_period is not None and not contiguous:
            alerts.add("period_gap")
        if contiguous and previous_statement:
            evidence[previous_statement["id"]] = previous_statement
            if opening is not None and opening != Decimal(previous_statement["closing"]):
                alerts.add("opening_discontinuity")
            old_commitment = _amount(previous_statement, "commitment")
            if old_commitment is not None and commitment is not None and commitment != old_commitment:
                alerts.add("commitment_changed")
        if prior_called is not None:
            if contiguous and previous_called is not None and prior_called != previous_called:
                alerts.add("prior_called_discontinuity")
                evidence.update(called_basis)
            called_basis = {statement["id"]: statement}
        elif contiguous:
            prior_called = previous_called
        else:
            called_basis = {}
        called = None if prior_called is None else prior_called + new_called
        if called is not None:
            called_basis.update((record["id"], record) for record in records if record["kind"] == "call")
            evidence.update(called_basis)
        uncalled = None if commitment is None or called is None else commitment - called
        if uncalled is not None and uncalled < ZERO:
            alerts.add("commitment_exceeded")

        components = {key: _amount(statement, key) or ZERO for key in COMPONENTS}
        expected = difference = None
        if opening is not None:
            expected = (
                opening + paid - distributions + components["adjustments"] + components["gains"]
                - components["fees"] - components["expenses"] - components["losses"]
            )
            difference = closing - expected
            if difference:
                alerts.add("balance_difference")
                _add_hypotheses(alerts, difference, paid, distributions, outstanding, components, duplicates)
        if duplicate_ids.intersection(evidence):
            alerts.add("possible_duplicate")

        yield {
            **dict(zip(("fund", "investor", "currency"), account)),
            "period": period,
            "opening": _render(opening),
            "closing": _render(closing),
            "calls": _render(paid),
            "distributions": _render(distributions),
            **{key: _render(value if statement else None) for key, value in components.items()},
            "expected": _render(expected),
            "difference": _render(difference),
            "commitment": _render(commitment),
            "called": _render(called),
            "uncalled": _render(uncalled),
            "outstanding": _render(outstanding),
            "status": "review" if alerts else "match",
            "alerts": sorted(alerts),
            "sources": [
                _source(record)
                for record in sorted(evidence.values(), key=lambda item: (item["date"], item["kind"], item["id"]))
            ],
        }
        previous_period = period
        previous_statement = statement
        previous_called = called


def reconcile(records: list[dict]) -> list[dict]:
    """Report observed cash and known notices, keeping unresolved evidence visible."""
    if not isinstance(records, list) or len(records) > MAX_RECORDS:
        raise ValueError("Expected a bounded list of records")
    by_id = {}
    accounts = defaultdict(lambda: defaultdict(list))
    for record in records:
        validate(record)
        identifier = record["id"]
        if identifier in by_id:
            raise ValueError("Duplicate record identifier")
        by_id[identifier] = record
        accounts[_account(record)][record["period"]].append(record)
    with localcontext(Context(prec=28)):
        return [
            row
            for account, quarters in sorted(accounts.items())
            for row in _reconcile_account(account, quarters, by_id)
        ]


def synthetic() -> list[dict]:
    """Supply original fixtures for a settled walk-through and review cases."""
    records = []

    def add(kind, identifier, day, fields, fund="Aurora", investor="Investidor A", currency="USD"):
        excerpt = " | ".join(f"{field_name}={value}" for field_name, value in fields.items())
        records.append({
            "id": identifier, "kind": kind, "fund": fund, "investor": investor,
            "currency": currency, "period": quarter_of(read_date(day, "date")), "date": day,
            **fields, "source": "synthetic-ledger-v3", "page": "1", "text": f"{identifier} | {excerpt}",
        })

    add("statement", "AU-Q1", "2026-03-31", {
        "opening": "100.00", "closing": "112.00", "commitment": "250.00", "prior_called": "0.00",
        "gains": "5.00", "fees": "3.00", "expected_ids": "AU-C1,AU-P1,AU-D1",
    })
    add("call", "AU-C1", "2026-03-05", {"amount": "80.00"})
    add("settlement", "AU-P1", "2026-03-19", {"amount": "30.00", "ref": "AU-C1"})
    add("distribution", "AU-D1", "2026-03-20", {"amount": "20.00"})
    add("statement", "AU-Q2", "2026-06-30", {
        "opening": "112.00", "closing": "151.00", "commitment": "250.00",
        "expected_ids": "AU-P2,AU-D2", "adjustments": "1.00",
    })
    add("settlement", "AU-P2", "2026-04-07", {"amount": "50.00", "ref": "AU-C1"})
    add("distribution", "AU-D2", "2026-05-25", {"amount": "12.00"})
    add("statement", "AU-EUR-Q1", "2026-03-31", {
        "opening": "60.00", "closing": "62.00", "gains": "2.00",
    }, currency="EUR")

    risk = {"fund": "Horizonte", "investor": "Investidor B", "currency": "BRL"}
    add("statement", "HZ-Q1", "2026-03-31", {
        "opening": "75.00", "closing": "71.00", "expected_ids": "HZ-D1,HZ-D3",
    }, **risk)
    add("distribution", "HZ-D1", "2026-03-12", {"amount": "4.00"}, **risk)
    add("distribution", "HZ-D2", "2026-03-12", {"amount": "4.00"}, **risk)
    return records
