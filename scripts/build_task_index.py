#!/usr/bin/env python3
"""Build or check the deterministic localization task index from supplied metadata."""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TSV_PATH = ROOT / "tsv" / "task_index.tsv"
MAX_TASK_RECORDS = 300
VALID_STATUSES = ("pending", "in_progress", "done", "blocked")

WORKS = (
    {
        "game": "SONOGO01",
        "work": "少女理论及其之后的周边",
        "story_file": "少女理论及其之后的周边.txt",
        "positions_file": "回填资料/SONOGO01_编号定位.json",
        "title_file": "章节标题与选项/少女理论及其之后的周边_章节标题.txt",
        "options_file": None,
    },
    {
        "game": "TSUKI021",
        "work": "近月少女的礼仪2.1",
        "story_file": "近月少女的礼仪2.1.txt",
        "positions_file": "回填资料/TSUKI021_编号定位.json",
        "title_file": "章节标题与选项/近月少女的礼仪2.1_章节标题.txt",
        "options_file": "章节标题与选项/近月少女的礼仪2.1_选项.txt",
    },
    {
        "game": "TSUKI022",
        "work": "近月少女的礼仪2.2",
        "story_file": "近月少女的礼仪2.2.txt",
        "positions_file": "回填资料/TSUKI022_编号定位.json",
        "title_file": "章节标题与选项/近月少女的礼仪2.2_章节标题.txt",
        "options_file": "章节标题与选项/近月少女的礼仪2.2_选项.txt",
    },
)

COLUMNS = (
    "task_id",
    "work",
    "game",
    "kind",
    "chapter",
    "chapter_title",
    "id_start",
    "id_end",
    "records",
    "source_file",
    "submission_file",
    "status",
)


def load_json(rel_path: str) -> dict:
    return json.loads((ROOT / rel_path).read_text("utf-8-sig"))


def chapter_records(meta: dict, story_file: str) -> tuple[list[dict], dict[str, list[tuple[int, str]]]]:
    records = meta["files"][story_file]["records"]
    chapters = meta["chapters"]
    by_chapter: dict[str, list[tuple[int, str]]] = {c["chapter"]: [] for c in chapters}
    for record_id, record in records.items():
        chapter = record["key"].split(":", 1)[0]
        if chapter not in by_chapter:
            raise ValueError(f"record {record_id} references unknown chapter {chapter}")
        by_chapter[chapter].append((int(record_id), record_id))
    prev_max = -1
    for c in chapters:
        items = sorted(by_chapter[c["chapter"]])
        if items:
            ids = [n for n, _ in items]
            if ids != list(range(ids[0], ids[-1] + 1)):
                raise ValueError(f"non-contiguous record ids in chapter {c['chapter']}")
            if ids[0] <= prev_max:
                raise ValueError(f"chapter {c['chapter']} is out of record order")
            prev_max = ids[-1]
            by_chapter[c["chapter"]] = items
    return chapters, by_chapter


def split_balanced(items: list[tuple[int, str]]) -> list[list[tuple[int, str]]]:
    parts = max(1, math.ceil(len(items) / MAX_TASK_RECORDS))
    base, extra = divmod(len(items), parts)
    chunks: list[list[tuple[int, str]]] = []
    cursor = 0
    for index in range(parts):
        size = base + (1 if index < extra else 0)
        chunks.append(items[cursor : cursor + size])
        cursor += size
    return chunks


def sorted_ids(records: dict) -> list[tuple[int, str]]:
    return sorted((int(k), k) for k in records)


def make_row(
    spec: dict,
    task_id: str,
    kind: str,
    chapter: str,
    chapter_title: str,
    items: list[tuple[int, str]],
    source_file: str,
    status_by_task: dict[str, str],
) -> dict:
    return {
        "task_id": task_id,
        "work": spec["work"],
        "game": spec["game"],
        "kind": kind,
        "chapter": chapter,
        "chapter_title": chapter_title,
        "id_start": items[0][1],
        "id_end": items[-1][1],
        "records": str(len(items)),
        "source_file": source_file,
        "submission_file": f"translations/{spec['game']}/{task_id}.txt",
        "status": status_by_task.get(task_id, "pending"),
    }


def build_rows(status_by_task: dict[str, str] | None = None) -> list[dict]:
    status_by_task = status_by_task or {}
    rows: list[dict] = []
    for spec in WORKS:
        meta = load_json(spec["positions_file"])
        chapters, by_chapter = chapter_records(meta, spec["story_file"])
        story_seq = 0
        for chapter in chapters:
            items = by_chapter[chapter["chapter"]]
            if not items:
                continue
            story_seq += 1
            chunks = split_balanced(items)
            for part_index, chunk in enumerate(chunks, 1):
                task_id = f"{spec['game']}-S{story_seq:03d}"
                if len(chunks) > 1:
                    task_id += f"-P{part_index}"
                rows.append(
                    make_row(
                        spec,
                        task_id,
                        "story",
                        chapter["chapter"],
                        chapter["title"],
                        chunk,
                        spec["story_file"],
                        status_by_task,
                    )
                )

        title_records = meta["files"][spec["title_file"]]["records"]
        title_id = f"{spec['game']}-T01"
        rows.append(
            make_row(
                spec,
                title_id,
                "title",
                "-",
                "全部章节标题",
                sorted_ids(title_records),
                spec["title_file"],
                status_by_task,
            )
        )

        if spec["options_file"]:
            option_records = meta["files"][spec["options_file"]]["records"]
            option_id = f"{spec['game']}-O01"
            rows.append(
                make_row(
                    spec,
                    option_id,
                    "choice",
                    "-",
                    "全部选项",
                    sorted_ids(option_records),
                    spec["options_file"],
                    status_by_task,
                )
            )
    return rows


def render_tsv(rows: list[dict]) -> str:
    lines = ["\t".join(COLUMNS)]
    for row in rows:
        values = []
        for column in COLUMNS:
            value = str(row[column])
            if "\t" in value or "\n" in value or "\r" in value:
                raise ValueError(f"invalid TSV character in {row['task_id']} column {column}")
            values.append(value)
        lines.append("\t".join(values))
    return "\n".join(lines) + "\n"


def load_existing_statuses(path: Path) -> tuple[dict[str, str], list[str]]:
    if not path.exists():
        return {}, []
    errors: list[str] = []
    text = path.read_text("utf-8-sig")
    reader = csv.DictReader(text.splitlines(), delimiter="\t")
    if reader.fieldnames != list(COLUMNS):
        return {}, [f"unexpected columns: {reader.fieldnames}"]
    statuses: dict[str, str] = {}
    for line_number, row in enumerate(reader, 2):
        task_id = row.get("task_id", "")
        status = row.get("status", "")
        if not task_id:
            errors.append(f"line {line_number}: missing task_id")
            continue
        if task_id in statuses:
            errors.append(f"line {line_number}: duplicate task_id {task_id}")
        if status not in VALID_STATUSES:
            errors.append(f"line {line_number}: invalid status {status!r} for {task_id}")
        statuses[task_id] = status
    return statuses, errors


def summary_lines(rows: list[dict]) -> list[str]:
    lines: list[str] = []
    totals = {"tasks": 0, "records": 0, "story": 0, "title": 0, "choice": 0}
    for spec in WORKS:
        game_rows = [row for row in rows if row["game"] == spec["game"]]
        by_kind = {kind: sum(int(row["records"]) for row in game_rows if row["kind"] == kind) for kind in ("story", "title", "choice")}
        records = sum(by_kind.values())
        lines.append(
            f"{spec['game']}: {len(game_rows)} tasks, {records:,} records "
            f"(story {by_kind['story']:,} / title {by_kind['title']:,} / choice {by_kind['choice']:,})"
        )
        totals["tasks"] += len(game_rows)
        totals["records"] += records
        for kind in ("story", "title", "choice"):
            totals[kind] += by_kind[kind]
    lines.append(
        f"Total: {totals['tasks']} tasks, {totals['records']:,} records "
        f"(story {totals['story']:,} / title {totals['title']:,} / choice {totals['choice']:,})"
    )
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify tsv/task_index.tsv matches baseline metadata")
    args = parser.parse_args(argv)

    existing_statuses, status_errors = load_existing_statuses(TSV_PATH)
    if status_errors:
        for error in status_errors:
            print(f"[FAIL] {error}", file=sys.stderr)
        return 1

    try:
        expected_rows = build_rows(existing_statuses)
    except (KeyError, ValueError, json.JSONDecodeError) as exc:
        print(f"[FAIL] cannot build task index: {exc}", file=sys.stderr)
        return 2

    if args.check:
        if not TSV_PATH.exists():
            print(f"[FAIL] missing {TSV_PATH.relative_to(ROOT)}", file=sys.stderr)
            return 1
        reader = csv.DictReader(TSV_PATH.read_text("utf-8-sig").splitlines(), delimiter="\t")
        if reader.fieldnames != list(COLUMNS):
            print(f"[FAIL] column mismatch: {reader.fieldnames}", file=sys.stderr)
            return 1
        actual_rows = list(reader)
        if len(actual_rows) != len(expected_rows):
            print(f"[FAIL] row count mismatch: actual {len(actual_rows)}, expected {len(expected_rows)}", file=sys.stderr)
            return 1
        mismatches = 0
        for actual, expected in zip(actual_rows, expected_rows):
            if actual != {key: str(value) for key, value in expected.items()}:
                if mismatches < 10:
                    diffs = [
                        f"{key}: actual={actual.get(key)!r} expected={expected[key]!r}"
                        for key in COLUMNS
                        if actual.get(key) != str(expected[key])
                    ]
                    print(f"[FAIL] {expected['task_id']}: " + "; ".join(diffs), file=sys.stderr)
                mismatches += 1
        if mismatches:
            print(f"[FAIL] {mismatches} task row(s) differ from baseline", file=sys.stderr)
            return 1
        for line in summary_lines(expected_rows):
            print(f"[PASS] {line}")
        return 0

    TSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    TSV_PATH.write_text(render_tsv(expected_rows), encoding="utf-8")
    for line in summary_lines(expected_rows):
        print(line)
    print(f"wrote {TSV_PATH.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
