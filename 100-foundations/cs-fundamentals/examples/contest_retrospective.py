#!/usr/bin/env python3
"""Summarize a manually kept contest event log; it makes no strategy prediction."""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import OrderedDict
from io import StringIO

EVENTS = {"read", "idea", "code", "failed_submission", "accepted", "pivot", "revisit"}


def summarize(text: str, duration: int) -> list[dict[str, object]]:
    reader = csv.DictReader(StringIO(text))
    required = {"problem", "minute", "event"}
    if reader.fieldnames is None or not required.issubset(reader.fieldnames):
        raise ValueError("CSV header must include: problem,minute,event")
    problems: OrderedDict[str, dict[str, object]] = OrderedDict()
    last_minute: dict[str, int] = {}
    accepted: set[str] = set()
    for line, row in enumerate(reader, start=2):
        problem = (row.get("problem") or "").strip()
        event = (row.get("event") or "").strip().lower()
        try:
            minute = int(row.get("minute") or "")
        except ValueError as exc:
            raise ValueError(f"line {line}: minute must be an integer") from exc
        if not problem or event not in EVENTS:
            raise ValueError(f"line {line}: missing problem or unknown event {event!r}")
        if not 0 <= minute <= duration:
            raise ValueError(f"line {line}: minute must be between 0 and {duration}")
        if minute < last_minute.get(problem, 0):
            raise ValueError(f"line {line}: events for {problem} are out of time order")
        if problem in accepted:
            raise ValueError(f"line {line}: {problem} already has an accepted event")
        last_minute[problem] = minute
        record = problems.setdefault(problem, {"problem": problem, "first_read": None,
            "first_idea": None, "first_code": None, "accepted_at": None,
            "failed_submissions": 0, "pivots": 0, "revisits": 0})
        if event != "read" and record["first_read"] is None:
            raise ValueError(f"line {line}: record read before other events for {problem}")
        if event in {"read", "idea", "code", "accepted"}:
            key = {"read": "first_read", "idea": "first_idea", "code": "first_code",
                   "accepted": "accepted_at"}[event]
            if record[key] is None:
                record[key] = minute
            if event == "accepted":
                accepted.add(problem)
        elif event == "failed_submission":
            record["failed_submissions"] = int(record["failed_submissions"]) + 1
        elif event == "pivot":
            record["pivots"] = int(record["pivots"]) + 1
        else:
            record["revisits"] = int(record["revisits"]) + 1
    if not problems:
        raise ValueError("CSV contains no event rows")
    result = []
    for record in problems.values():
        start = record["first_read"]
        for source, target in (("first_idea", "read_to_first_idea"),
                               ("first_code", "read_to_first_code"),
                               ("accepted_at", "read_to_acceptance")):
            end = record[source]
            record[target] = end - start if start is not None and end is not None else None
        result.append(record)
    return result


def self_test() -> None:
    sample = ("problem,minute,event\nA,0,read\nA,4,idea\nA,7,code\n"
              "A,12,failed_submission\nA,19,accepted\nB,1,read\nB,5,pivot\n")
    result = summarize(sample, 120)
    assert result[0]["read_to_first_idea"] == 4
    assert result[0]["read_to_first_code"] == 7
    assert result[0]["read_to_acceptance"] == 19
    assert result[0]["failed_submissions"] == 1
    assert result[1]["accepted_at"] is None and result[1]["pivots"] == 1
    for bad in ("", "problem,minute,event\nA,x,read\n",
                "problem,minute,event\nA,121,read\n",
                "problem,minute,event\nA,-1,read\n",
                "problem,minute,event\nA,2,idea\nA,1,code\n",
                "problem,minute,event\nA,1,read\nA,2,accepted\nA,3,revisit\n",
                "problem,minute,event\nA,1,unknown\n",
                "problem,minute,event\nA,1,idea\n"):
        try:
            summarize(bad, 120)
        except ValueError:
            pass
        else:
            raise AssertionError(f"invalid log was accepted: {bad!r}")
    print("9 retrospective-log cases passed")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--duration-minutes", type=int, help="official event duration")
    parser.add_argument("--self-test", action="store_true", help="run local contract checks")
    args = parser.parse_args()
    if args.self_test:
        self_test()
        return 0
    if args.duration_minutes is None or args.duration_minutes <= 0:
        parser.error("--duration-minutes must be a positive integer")
    try:
        summary = summarize(sys.stdin.read(), args.duration_minutes)
    except ValueError as exc:
        print(f"invalid event log: {exc}", file=sys.stderr)
        return 2
    json.dump(summary, sys.stdout, indent=2)
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
