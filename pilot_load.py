"""Measure bounded, synthetic workloads with python -B pilot_load.py."""
import argparse
from collections import defaultdict
import json
import math
import os
from pathlib import Path
import platform
from random import Random
import resource
import sqlite3
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter, process_time

from pilot import Pilot

SEED = 20261223
SIZES = (5, 50, 500)
REPEATS = 7
TIME_LIMIT = 5
RSS_LIMIT = 256 * 1024**2
KEY = ("fund", "investor", "currency")
MONEY = (
    "opening", "closing", "calls", "distributions", "adjustments", "fees",
    "expenses", "gains", "losses", "expected", "difference", "commitment",
    "called", "uncalled", "outstanding",
)
QUARTERS = ("2026-Q1", "2026-Q2")


def _account(row):
    return tuple(row[key] for key in KEY)


def _amount(cents):
    return f"{cents // 100}.{cents % 100:02d}"


def _cents(amount):
    return int(amount.replace(".", ""))


def _accounts(count):
    rng = Random(SEED)
    for index in range(count):
        opening = rng.randint(10000, 99999)
        stem = f"SYN-{index:03d}"
        notice = f"{stem}-N"
        common = dict(fund=f"Fund {index // 2 % 9}", investor=f"LP {index // 2:03d}",
                      currency=("USD", "EUR")[index % 2])

        def row(suffix, kind, day, period, **fields):
            return dict(common, id=f"{stem}-{suffix}", kind=kind, date=day,
                        period=QUARTERS[period], source=f"{stem}-{suffix}.pdf", page="1", **fields)

        yield [
            row("Q1", "statement", "2026-03-31", 0, opening=_amount(opening),
                closing=_amount(opening + 3000), commitment="3000.00", prior_called="0.00"),
            row("N", "call", "2026-03-02", 0, amount="80.00", due="2026-03-31"),
            row("P1", "settlement", "2026-03-19", 0, amount="30.00", ref=notice),
            row("Q2", "statement", "2026-06-30", 1, opening=_amount(opening + 3000),
                closing=_amount(opening + 8000), commitment="3000.00"),
            row("P2", "settlement", "2026-04-15", 1, amount="50.00", ref=notice),
        ]


def _flatten(accounts):
    return [row for account in accounts for row in account]


def _spreadsheet(rows):
    """Original equivalent of an account/quarter sheet using integer-cent cells."""
    accounts = defaultdict(list)
    for row in rows:
        accounts[_account(row)].append(row)
    result = {}
    for account, events in accounts.items():
        notice, = [row for row in events if row["kind"] == "call"]
        cash = [row for row in events if row["kind"] == "settlement" and row["ref"] == notice["id"]]
        called = _cents(notice["amount"])
        for quarter in QUARTERS:
            statement, = [row for row in events
                          if row["kind"] == "statement" and row["period"] == quarter]
            opening = _cents(statement["opening"])
            closing = _cents(statement["closing"])
            paid = sum(_cents(row["amount"]) for row in cash if row["period"] == quarter)
            outstanding = called - sum(_cents(row["amount"]) for row in cash if row["period"] <= quarter)
            commitment = _cents(statement["commitment"])
            expected = opening + paid
            values = (opening, closing, paid, 0, 0, 0, 0, 0, 0, expected,
                      closing - expected, commitment, called, commitment - called, outstanding)
            ids = tuple(sorted(row["id"] for row in events if row["period"] <= quarter))
            alerts = ("call_partial",) if outstanding else ()
            result[(*account, quarter)] = values, ids, alerts
    return result


def _projection(rows):
    result = {}
    for row in rows:
        key = (*_account(row), row["period"])
        if key in result:
            raise RuntimeError("Duplicate reconciliation row")
        result[key] = (tuple(_cents(row[field]) for field in MONEY),
                       tuple(sorted(source["id"] for source in row["sources"])),
                       tuple(row["alerts"]))
    return result


def _packet(org, rows):
    return dict(org=org, version={"office": 1, "bank": 2}[org], batch="LOAD-01", rows=rows)


def _verify_received(observed, expected):
    if len(observed) != len(expected) or {row["id"]: row for row in observed} != {
        row["id"]: row for row in expected
    }:
        raise RuntimeError("Stored rows or origin fields differ")


def _peak_rss_bytes():
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak if sys.platform == "darwin" else peak * 1024


def _check_peak():
    peak = _peak_rss_bytes()
    if peak >= RSS_LIMIT:
        raise RuntimeError("Worker reached the 256 MiB RSS stop threshold")
    return peak


def _timed(action):
    cpu, wall = process_time(), perf_counter()
    result = action()
    stats = dict(wall_s=perf_counter() - wall, cpu_s=process_time() - cpu)
    _check_peak()
    return result, stats


def _sample(size, repetition):
    rows = _flatten(_accounts(size // 5))
    Random(SEED).shuffle(rows)
    with Pilot() as pilot:
        def engine():
            pilot.send("bank.analyst", _packet("bank", rows))
            return _projection(pilot.report("bank.analyst"))

        methods = [("spreadsheet", lambda: _spreadsheet(rows)), ("engine", engine)]
        if repetition % 2:
            methods.reverse()
        results, stats = {}, {}
        for name, action in methods:
            results[name], stats[name] = _timed(action)
        _verify_received(pilot.rows("bank.analyst"), rows)
        if results["spreadsheet"] != results["engine"]:
            raise RuntimeError("Spreadsheet and engine differ on values, alerts or evidence IDs")
    return dict(order=[name for name, _ in methods], methods=stats,
                reconciliation_rows=len(results["engine"]), peak_rss_bytes=_check_peak())


def _edge():
    accounts = list(_accounts(101))
    with Pilot() as pilot:
        try:
            pilot.send("bank.analyst", _packet("bank", _flatten(accounts)[:501]))
        except ValueError:
            if pilot.rows("bank.analyst") or pilot.report("bank.analyst"):
                raise RuntimeError("Rejected packet created partial state") from None
        else:
            raise RuntimeError("501-record packet was accepted")

        shards = {"bank": _flatten(accounts[:50]), "office": _flatten(accounts[50:])}
        for org, rows in shards.items():
            pilot.send(f"{org}.analyst", _packet(org, rows))
            _check_peak()
        combined = {}
        for org, rows in shards.items():
            actor = f"{org}.analyst"
            observed = _projection(pilot.report(actor))
            _verify_received(pilot.rows(actor), rows)
            if combined.keys() & observed.keys() or observed != _spreadsheet(rows):
                raise RuntimeError("A partition splits accounts or its reconciliation differs")
            combined.update(observed)
        if combined != _spreadsheet(_flatten(accounts)):
            raise RuntimeError("Partitioned and whole-lot reconciliations differ")
    return dict(rejected_records=501, rejection_atomic=True,
                accepted_records={org: len(rows) for org, rows in shards.items()},
                accounts=101, reconciliation_rows=len(combined), peak_rss_bytes=_check_peak())


def _isolated(mode, repetition=0):
    script = Path(__file__).resolve()
    args = [sys.executable, "-B", str(script), "--worker", str(mode), str(repetition)]
    with TemporaryDirectory(prefix="fund-load-") as temporary:
        deadline = perf_counter() + TIME_LIMIT
        with subprocess.Popen(args, env=dict(os.environ, TMPDIR=temporary),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as child:
            can_sample_rss = True
            live_rss_samples = 0
            try:
                while True:
                    remaining = deadline - perf_counter()
                    if remaining <= 0:
                        raise RuntimeError("Worker reached the five-second stop threshold")
                    try:
                        timeout = min(0.05, remaining) if can_sample_rss else remaining
                        output, error = child.communicate(timeout=timeout)
                        break
                    except subprocess.TimeoutExpired:
                        remaining = deadline - perf_counter()
                        if remaining <= 0 or not can_sample_rss:
                            continue
                        # The native ps command uses KiB on both supported systems.
                        try:
                            probe = subprocess.run(
                                ["/bin/ps", "-o", "rss=", "-p", str(child.pid)],
                                capture_output=True, text=True, timeout=min(0.05, remaining),
                            )
                        except subprocess.TimeoutExpired:
                            continue
                        except (FileNotFoundError, PermissionError):
                            can_sample_rss = False
                            continue
                        rss = probe.stdout.strip()
                        if rss.isdecimal():
                            live_rss_samples += 1
                            if int(rss) * 1024 >= RSS_LIMIT:
                                raise RuntimeError("Worker reached the 256 MiB RSS stop threshold")
                if child.returncode:
                    raise RuntimeError(f"Load worker failed ({child.returncode}): {error.strip()}")
                return dict(json.loads(output), live_rss_samples=live_rss_samples,
                            live_rss_probe_denied=not can_sample_rss)
            finally:
                if child.poll() is None:
                    child.kill()
                    child.communicate()


def _percentiles(values):
    ordered = sorted(values)
    return dict(p50=median(ordered), p95=ordered[math.ceil(0.95 * len(ordered)) - 1])


def report():
    """Return technical measurements and synthetic correctness results as JSON data."""
    if sys.platform not in ("darwin", "linux"):
        raise RuntimeError("This local benchmark needs macOS or Linux")
    loads = []
    for size in SIZES:
        samples = [_isolated(size, repetition) for repetition in range(REPEATS)]
        summary = {}
        for method in ("spreadsheet", "engine"):
            stats = [sample["methods"][method] for sample in samples]
            summary[method] = {
                "wall_s": _percentiles([sample["wall_s"] for sample in stats]),
                "cpu_s": _percentiles([sample["cpu_s"] for sample in stats]),
                "records_per_s": _percentiles([size / sample["wall_s"] for sample in stats]),
            }
        loads.append(dict(records=size, accounts=size // 5, parity=True, samples=samples,
                          methods=summary, peak_rss_bytes=_percentiles(
                              [sample["peak_rss_bytes"] for sample in samples])))
    return dict(
        synthetic=True, seed=SEED, repetitions=REPEATS, pilot_version=7,
        host=dict(system=platform.system(), release=platform.release(), arch=platform.machine(),
                  logical_cpus=os.cpu_count(), python=platform.python_version(),
                  sqlite=sqlite3.sqlite_version),
        worker_limit=dict(wall_s=TIME_LIMIT, rss_bytes=RSS_LIMIT), loads=loads,
        boundary=_isolated("boundary"),
        method=dict(
            spreadsheet="In-memory calculation from the same records, without persistence",
            engine="Send, SQLite persistence, reconciliation and comparable result projection",
            timing="Technical latency only; no import/startup, human work, or time saved inferred",
            memory="Peak worker RSS with phase checks and live sampling when permitted",
            percentiles="Median and nearest-rank p95; with seven samples p95 is the maximum",
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--worker", nargs=2, help=argparse.SUPPRESS)
    options = parser.parse_args()
    if options.worker:
        mode, repetition = options.worker
        if mode == "boundary":
            result = _edge()
        elif mode in {str(size) for size in SIZES} and repetition in map(str, range(REPEATS)):
            result = _sample(int(mode), int(repetition))
        else:
            parser.error("Invalid worker arguments")
    else:
        result = report()
    print(json.dumps(result, sort_keys=True, allow_nan=False))
