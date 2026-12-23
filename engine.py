"""Reconcile the bundled synthetic capital accounts with settled notices."""

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Context, Decimal, localcontext
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile


ROOT = Path(__file__).resolve().parent
SAMPLES = ROOT / "samples"
MAX_DOCUMENT_BYTES = 65_536
ZERO = Decimal("0.00")
COMMON = ("id", "fund", "period", "currency")
STATEMENT = (*COMMON, "date", "opening", "adjustments", "closing")
NOTICE = (*COMMON, "notice_date", "settlement_date", "status", "amount")


@dataclass
class Account:
    opening: Decimal
    adjustments: Decimal
    closing: Decimal
    calls: Decimal = ZERO
    distributions: Decimal = ZERO
    sources: list[dict] = field(default_factory=list)


def read_records(path, columns):
    """Yield ordered field values and the original page and line."""
    try:
        with path.open("rb") as document:
            raw = document.read(MAX_DOCUMENT_BYTES + 1)
        if len(raw) > MAX_DOCUMENT_BYTES:
            raise ValueError(f"{path.name}: document exceeds the size limit")
        lines = raw.decode("utf-8").split("\n")
    except (OSError, UnicodeError) as error:
        raise ValueError(f"{path.name}: unreadable UTF-8 document") from error

    page = 0
    has_record = False
    for line_number, line in enumerate(lines, start=1):
        line = line.removesuffix("\r")
        if line == "":
            continue
        location = f"{path.name}, line {line_number}"
        marker = re.fullmatch(r"=== Page ([1-9][0-9]{0,3}) ===", line)
        if marker:
            if int(marker[1]) != page + 1 or (page and not has_record):
                raise ValueError(f"{location}: invalid page sequence")
            page += 1
            has_record = False
            continue

        pairs = [item.partition("=") for item in line.split(" | ")]
        if not page or tuple(key for key, _, _ in pairs) != columns:
            raise ValueError(f"{location}: invalid record fields")
        if any(separator != "=" or not value for _, separator, value in pairs):
            raise ValueError(f"{location}: missing field value")
        has_record = True
        yield {key: value for key, _, value in pairs}, page, line
    if not has_record:
        raise ValueError(f"{path.name}: pages must contain records")


def record_key(record):
    identifier = record["id"]
    fund = record["fund"]
    period = record["period"]
    currency = record["currency"]
    if not re.fullmatch(r"[A-Z][A-Z0-9-]{1,39}", identifier):
        raise ValueError("Invalid document identifier")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 &.'-]{0,59}", fund) or fund.endswith(" "):
        raise ValueError(f"{identifier}: invalid fund")
    if not re.fullmatch(r"20[0-9]{2}-Q[1-4]", period):
        raise ValueError(f"{identifier}: invalid quarter")
    if not re.fullmatch(r"[A-Z]{3}", currency):
        raise ValueError(f"{identifier}: invalid currency code")
    return fund, period, currency


def read_date(value, identifier):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError(f"{identifier}: invalid date")
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise ValueError(f"{identifier}: invalid date") from error


def read_amount(value, identifier):
    if value == "-0.00" or not re.fullmatch(r"-?(0|[1-9][0-9]{0,11})\.[0-9]{2}", value):
        raise ValueError(f"{identifier}: invalid amount")
    return Decimal(value)


def quarter_end(period):
    year = int(period[:4])
    quarter = int(period[-1])
    if quarter == 4:
        return date(year, 12, 31)
    return date(year, quarter * 3 + 1, 1) - timedelta(days=1)


def quarter_of(day):
    return f"{day.year:04d}-Q{(day.month - 1) // 3 + 1}"


def source_for(record, page, line, kind, day, seen):
    identifier = record["id"]
    if identifier in seen:
        raise ValueError(f"{identifier}: duplicate document identifier")
    seen.add(identifier)
    return {"id": identifier, "page": page, "date": day.isoformat(), "kind": kind, "text": line}


def verify_continuity(accounts):
    series = {}
    for (fund, period, currency), account in accounts.items():
        series.setdefault((fund, currency), []).append((period, account))
    for (fund, currency), observations in series.items():
        observations.sort()
        for (previous, before), (current, after) in zip(observations, observations[1:]):
            if quarter_of(quarter_end(previous) + timedelta(days=1)) != current:
                raise ValueError(f"{fund} {currency}: gap between {previous} and {current}")
            if before.closing != after.opening:
                raise ValueError(f"{fund} {currency} {current}: opening does not match prior closing")


def load_accounts():
    accounts = {}
    seen = set()
    for record, page, line in read_records(SAMPLES / "capital-statements.txt", STATEMENT):
        key = record_key(record)
        _, period, _ = key
        identifier = record["id"]
        day = read_date(record["date"], identifier)
        if day != quarter_end(period):
            raise ValueError(f"{identifier}: statement date does not close the quarter")
        if key in accounts:
            raise ValueError(f"{identifier}: duplicate statement for fund, quarter and currency")
        account = Account(
            opening=read_amount(record["opening"], identifier),
            adjustments=read_amount(record["adjustments"], identifier),
            closing=read_amount(record["closing"], identifier),
        )
        account.sources.append(source_for(record, page, line, "statement", day, seen))
        accounts[key] = account

    verify_continuity(accounts)
    for filename, kind in (("capital-calls.txt", "call"), ("distributions.txt", "distribution")):
        for record, page, line in read_records(SAMPLES / filename, NOTICE):
            key = record_key(record)
            identifier = record["id"]
            if key not in accounts:
                raise ValueError(f"{identifier}: missing statement for fund, quarter and currency")
            amount = read_amount(record["amount"], identifier)
            if amount <= ZERO:
                raise ValueError(f"{identifier}: notices require a positive amount")

            notice_date = read_date(record["notice_date"], identifier)
            if record["status"] == "settled":
                day = read_date(record["settlement_date"], identifier)
                if day < notice_date:
                    raise ValueError(f"{identifier}: settlement predates notice")
            elif record["status"] == "pending" and record["settlement_date"] == "-":
                day = notice_date
            else:
                raise ValueError(f"{identifier}: inconsistent settlement status")
            if quarter_of(day) != key[1]:
                raise ValueError(f"{identifier}: event date does not match the quarter")

            account = accounts[key]
            account.sources.append(source_for(record, page, line, kind, day, seen))
            if record["status"] == "settled":
                if kind == "call":
                    account.calls += amount
                else:
                    account.distributions += amount
    return accounts


def build():
    """Return a deterministic report from the bundled fixtures."""
    rows = []
    with localcontext(Context(prec=28)):
        for (fund, period, currency), account in load_accounts().items():
            expected = account.opening + account.calls - account.distributions + account.adjustments
            difference = account.closing - expected
            rows.append({
                "fund": fund,
                "period": period,
                "currency": currency,
                "opening": format(account.opening, ".2f"),
                "calls": format(account.calls, ".2f"),
                "distributions": format(account.distributions, ".2f"),
                "adjustments": format(account.adjustments, ".2f"),
                "closing": format(account.closing, ".2f"),
                "expected": format(expected, ".2f"),
                "difference": format(difference, ".2f"),
                "status": "match" if difference == ZERO else "review",
                "sources": account.sources,
            })
    return {"version": "1.0", "synthetic": True, "rows": rows}


def main():
    output = ROOT / "web" / "report.json"
    report = json.dumps(build(), ensure_ascii=False, indent=2) + "\n"
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=output.parent, delete=False) as file:
        temporary = Path(file.name)
        try:
            file.write(report)
            file.close()
            temporary.replace(output)
        finally:
            temporary.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
