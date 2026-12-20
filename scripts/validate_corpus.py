#!/usr/bin/env python3
"""Validate baseline localization inputs and per-task translation submissions."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_task_index as task_index  # noqa: E402

HASHES_PATH = ROOT / "analysis" / "input_hashes.sha256"
TASK_INDEX_PATH = ROOT / "tsv" / "task_index.tsv"
RECORD_RE = re.compile(r"^\[(\d+)\] (.*)$")
HASH_LINE_RE = re.compile(r"^([0-9a-f]{64})  (.+)$")
KANA_RE = re.compile(r"[\u3040-\u30ff]")
CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")

_BASELINE_CACHE: dict[str, dict] = {}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def expected_input_paths() -> list[str]:
    paths = {"回填资料/使用说明.md", "现译参考/人名对照.txt"}
    for spec in task_index.WORKS:
        paths.add(spec["story_file"])
        paths.add(spec["positions_file"])
        paths.add(spec["title_file"])
        if spec["options_file"]:
            paths.add(spec["options_file"])
        story_stem = Path(spec["story_file"]).stem
        paths.add(f"现译参考/{story_stem}_现译.txt")
    return sorted(paths)


def parse_baseline(rel_path: str) -> dict:
    if rel_path in _BASELINE_CACHE:
        return _BASELINE_CACHE[rel_path]
    path = ROOT / rel_path
    errors: list[str] = []
    result = {"path": rel_path, "records": [], "header": [], "errors": errors}
    if not path.exists():
        errors.append(f"{rel_path}: file is missing")
        _BASELINE_CACHE[rel_path] = result
        return result
    raw = path.read_bytes()
    if not raw.startswith(b"\xef\xbb\xbf"):
        errors.append(f"{rel_path}: missing UTF-8 BOM")
    if b"\r\n" not in raw:
        errors.append(f"{rel_path}: expected CRLF line endings")
    else:
        without_crlf = raw.replace(b"\r\n", b"")
        if b"\n" in without_crlf or b"\r" in without_crlf:
            errors.append(f"{rel_path}: mixed line endings")
    if not raw.endswith(b"\r\n"):
        errors.append(f"{rel_path}: missing final CRLF")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        errors.append(f"{rel_path}: invalid UTF-8 ({exc})")
        _BASELINE_CACHE[rel_path] = result
        return result

    seen_record = False
    records: list[tuple[str, str, int]] = []
    header: list[str] = []
    for line_number, line in enumerate(text.splitlines(), 1):
        match = RECORD_RE.match(line)
        if match:
            seen_record = True
            records.append((match.group(1), match.group(2), line_number))
        elif not seen_record:
            header.append(line)
        elif line.strip():
            errors.append(f"{rel_path}:{line_number}: unexpected non-record line")
    if not records:
        errors.append(f"{rel_path}: no records found")
    result["records"] = records
    result["header"] = header
    _BASELINE_CACHE[rel_path] = result
    return result


def check_contiguous_ids(records: list[tuple[str, str, int]], label: str) -> list[str]:
    if not records:
        return [f"{label}: no records"]
    errors: list[str] = []
    ids = [rid for rid, _, _ in records]
    width = len(ids[0])
    if any(len(rid) != width or not rid.isdigit() for rid in ids):
        errors.append(f"{label}: inconsistent ID width or non-numeric ID")
        return errors
    expected = [f"{index:0{width}d}" for index in range(1, len(ids) + 1)]
    if ids != expected:
        errors.append(f"{label}: IDs are not contiguous 1..{len(ids)} with {width}-digit padding")
    if any(not text.strip() for _, text, _ in records):
        errors.append(f"{label}: contains empty record text")
    return errors


def check_header(parsed: dict, expected_nonempty: int, label: str) -> list[str]:
    header = parsed["header"]
    nonempty = [line for line in header if line.strip()]
    errors: list[str] = []
    if len(nonempty) != expected_nonempty:
        errors.append(f"{label}: expected {expected_nonempty} header line(s), found {len(nonempty)}")
    if not header or header[-1].strip():
        errors.append(f"{label}: missing blank line between header and records")
    if any(not line.strip() for line in header[:-1]):
        errors.append(f"{label}: unexpected blank line inside header")
    return errors


def check_input_hashes() -> tuple[list[str], int]:
    errors: list[str] = []
    if not HASHES_PATH.exists():
        return [f"missing hash manifest {HASHES_PATH.relative_to(ROOT)}"], 0
    entries: dict[str, str] = {}
    for line_number, line in enumerate(HASHES_PATH.read_text("utf-8").splitlines(), 1):
        if not line.strip():
            continue
        match = HASH_LINE_RE.match(line)
        if not match:
            errors.append(f"{HASHES_PATH.relative_to(ROOT)}:{line_number}: malformed manifest line")
            continue
        digest, rel_path = match.groups()
        if rel_path in entries:
            errors.append(f"hash manifest lists {rel_path} more than once")
        entries[rel_path] = digest
    expected = expected_input_paths()
    missing_entries = sorted(set(expected) - set(entries))
    extra_entries = sorted(set(entries) - set(expected))
    if missing_entries:
        errors.append(f"hash manifest missing: {', '.join(missing_entries)}")
    if extra_entries:
        errors.append(f"hash manifest has unexpected entries: {', '.join(extra_entries)}")
    verified = 0
    for rel_path in expected:
        if rel_path not in entries:
            continue
        path = ROOT / rel_path
        if not path.exists():
            errors.append(f"{rel_path}: file is missing")
            continue
        actual = sha256_file(path)
        if actual != entries[rel_path]:
            errors.append(f"{rel_path}: sha256 mismatch (expected {entries[rel_path]}, got {actual})")
        else:
            verified += 1
    return errors, verified


def check_work(spec: dict) -> tuple[list[str], dict]:
    errors: list[str] = []
    stats: dict[str, int] = {}
    story_file = spec["story_file"]
    title_file = spec["title_file"]
    options_file = spec["options_file"]
    reference_file = f"现译参考/{Path(story_file).stem}_现译.txt"

    try:
        meta = task_index.load_json(spec["positions_file"])
    except (OSError, json.JSONDecodeError) as exc:
        return [f"{spec['positions_file']}: cannot read JSON ({exc})"], stats

    for key in ("work", "game", "project", "source", "total", "skipped", "chapters", "files"):
        if key not in meta:
            errors.append(f"{spec['game']}: position JSON missing key {key}")
    if meta.get("work") != spec["work"] or meta.get("game") != spec["game"]:
        errors.append(f"{spec['game']}: position JSON work/game does not match spec")

    story = parse_baseline(story_file)
    reference = parse_baseline(reference_file)
    title = parse_baseline(title_file)
    options = parse_baseline(options_file) if options_file else None
    for parsed, expected_header, label in (
        (story, 3, story_file),
        (reference, 2, reference_file),
        (title, 2, title_file),
    ):
        errors.extend(parsed["errors"])
        errors.extend(check_contiguous_ids(parsed["records"], label))
        errors.extend(check_header(parsed, expected_header, label))
    if options:
        errors.extend(options["errors"])
        errors.extend(check_contiguous_ids(options["records"], options_file))
        errors.extend(check_header(options, 2, options_file))

    story_records = story["records"]
    reference_records = reference["records"]
    title_records = title["records"]
    option_records = options["records"] if options else []
    stats = {
        "story": len(story_records),
        "reference": len(reference_records),
        "titles": len(title_records),
        "options": len(option_records),
    }

    # Story header count check
    story_header = "\n".join(story["header"])
    declared = re.search(r"共\s*(\d+)\s*条", story_header)
    if declared and int(declared.group(1)) != len(story_records):
        errors.append(f"{story_file}: header declares {declared.group(1)} records, found {len(story_records)}")

    if [rid for rid, _, _ in story_records] != [rid for rid, _, _ in reference_records]:
        errors.append(f"{spec['game']}: reference IDs do not match story IDs in order")
    if any(not text.strip() for _, text, _ in reference_records):
        errors.append(f"{reference_file}: contains empty translation")

    files = meta.get("files", {})
    for expected_file in (story_file, title_file) + ((options_file,) if options_file else ()):
        if expected_file not in files:
            errors.append(f"{spec['game']}: position JSON missing files entry {expected_file}")
    if errors:
        return errors, stats

    if meta["skipped"] != 0:
        errors.append(f"{spec['game']}: skipped is {meta['skipped']}, expected 0")
    if meta["total"] != len(story_records):
        errors.append(f"{spec['game']}: total is {meta['total']}, story records {len(story_records)}")

    story_json = files[story_file]["records"]
    if len(story_json) != len(story_records):
        errors.append(f"{spec['game']}: story JSON records {len(story_json)} != story lines {len(story_records)}")
    story_by_id = {rid: text for rid, text, _ in story_records}
    if set(story_json) != set(story_by_id):
        errors.append(f"{spec['game']}: story JSON IDs differ from story text IDs")
    required_story_fields = ("key", "line", "voice", "speaker", "jp", "previousFile", "previousNumber", "speakerCN")
    for rid, text in story_by_id.items():
        record = story_json.get(rid)
        if record is None:
            continue
        for field in required_story_fields:
            if field not in record:
                errors.append(f"{spec['game']}: story record {rid} missing field {field}")
                break
        if record.get("jp") != text:
            errors.append(f"{spec['game']}: story record {rid} jp text differs from source file")
            break

    chapters = meta["chapters"]
    chapter_names = [chapter["chapter"] for chapter in chapters]
    if len(chapter_names) != len(set(chapter_names)):
        errors.append(f"{spec['game']}: duplicate chapter entries in position JSON")
    chapter_set = set(chapter_names)
    by_chapter: dict[str, list[int]] = {name: [] for name in chapter_names}
    bad_prefix = 0
    for rid, record in story_json.items():
        prefix = record["key"].split(":", 1)[0]
        if prefix not in chapter_set:
            bad_prefix += 1
            continue
        by_chapter[prefix].append(int(rid))
    if bad_prefix:
        errors.append(f"{spec['game']}: {bad_prefix} story record(s) reference unknown chapter")
    previous_max = -1
    for chapter in chapters:
        for field in ("chapter", "source", "line", "title", "period"):
            if field not in chapter:
                errors.append(f"{spec['game']}: chapter entry missing field {field}")
                break
        ids = sorted(by_chapter.get(chapter["chapter"], []))
        if ids:
            if ids != list(range(ids[0], ids[-1] + 1)):
                errors.append(f"{spec['game']}: chapter {chapter['chapter']} IDs are not contiguous")
            if ids[0] <= previous_max:
                errors.append(f"{spec['game']}: chapter {chapter['chapter']} is out of story order")
            previous_max = ids[-1]

    title_json = files[title_file]["records"]
    if len(title_json) != len(chapters):
        errors.append(f"{spec['game']}: title JSON records {len(title_json)} != chapters {len(chapters)}")
    if len(title_records) != len(chapters):
        errors.append(f"{spec['game']}: title file records {len(title_records)} != chapters {len(chapters)}")
    title_by_id = {rid: text for rid, text, _ in title_records}
    if set(title_json) != set(title_by_id):
        errors.append(f"{spec['game']}: title JSON IDs differ from title file IDs")
    for index, chapter in enumerate(chapters, 1):
        rid = f"{index:04d}"
        record = title_json.get(rid)
        if record is None:
            errors.append(f"{spec['game']}: title JSON missing ID {rid}")
            continue
        if record.get("key") != f"{chapter['chapter']}:title":
            errors.append(f"{spec['game']}: title {rid} key does not match chapter {chapter['chapter']}")
        if record.get("jp") != chapter["title"]:
            errors.append(f"{spec['game']}: title {rid} differs from chapter metadata title")
        if title_by_id.get(rid) != chapter["title"]:
            errors.append(f"{spec['game']}: title {rid} text differs from chapter metadata title")

    if options_file:
        option_json = files[options_file]["records"]
        if len(option_json) != len(option_records):
            errors.append(f"{spec['game']}: option JSON records {len(option_json)} != option lines {len(option_records)}")
        option_by_id = {rid: text for rid, text, _ in option_records}
        if set(option_json) != set(option_by_id):
            errors.append(f"{spec['game']}: option JSON IDs differ from option file IDs")
        for rid, text in option_by_id.items():
            record = option_json.get(rid)
            if record is None:
                continue
            for field in ("key", "index", "label", "file", "line", "jp"):
                if field not in record:
                    errors.append(f"{spec['game']}: option record {rid} missing field {field}")
                    break
            if record.get("jp") != text:
                errors.append(f"{spec['game']}: option record {rid} jp text differs from option file")

    return errors, stats


def check_task_index() -> list[str]:
    if not TASK_INDEX_PATH.exists():
        return [f"missing {TASK_INDEX_PATH.relative_to(ROOT)}"]
    statuses, status_errors = task_index.load_existing_statuses(TASK_INDEX_PATH)
    if status_errors:
        return status_errors
    try:
        expected_rows = task_index.build_rows(statuses)
    except (KeyError, ValueError, json.JSONDecodeError) as exc:
        return [f"cannot rebuild task index: {exc}"]
    reader = csv.DictReader(TASK_INDEX_PATH.read_text("utf-8-sig").splitlines(), delimiter="\t")
    if reader.fieldnames != list(task_index.COLUMNS):
        return [f"task index columns differ: {reader.fieldnames}"]
    actual_rows = list(reader)
    errors: list[str] = []
    if len(actual_rows) != len(expected_rows):
        return [f"task index row count {len(actual_rows)} != expected {len(expected_rows)}"]
    for actual, expected in zip(actual_rows, expected_rows):
        expected_row = {key: str(value) for key, value in expected.items()}
        if actual != expected_row:
            diffs = [key for key in task_index.COLUMNS if actual.get(key) != expected_row[key]]
            errors.append(f"task index row {expected['task_id']} differs in: {', '.join(diffs)}")
            if len(errors) >= 10:
                break
    return errors


def check_inputs() -> bool:
    errors: list[str] = []
    hash_errors, verified = check_input_hashes()
    errors.extend(hash_errors)
    if hash_errors:
        for error in hash_errors:
            print(f"[FAIL] {error}")
    else:
        print(f"[PASS] {verified} input file hashes match analysis/input_hashes.sha256")

    totals = {"story": 0, "reference": 0, "titles": 0, "options": 0}
    for spec in task_index.WORKS:
        work_errors, stats = check_work(spec)
        errors.extend(work_errors)
        for key in totals:
            totals[key] += stats.get(key, 0)
        if work_errors:
            for error in work_errors[:10]:
                print(f"[FAIL] {error}")
        else:
            print(
                f"[PASS] {spec['game']} {spec['work']}: story={stats['story']:,} "
                f"reference={stats['reference']:,} titles={stats['titles']:,} options={stats['options']:,}"
            )
    index_errors = check_task_index()
    errors.extend(index_errors)
    if index_errors:
        for error in index_errors[:10]:
            print(f"[FAIL] {error}")
    else:
        print("[PASS] tsv/task_index.tsv matches baseline metadata")
    if errors:
        print(f"[FAIL] baseline validation found {len(errors)} error(s)")
        return False
    print(
        f"[PASS] baseline totals: story={totals['story']:,} titles={totals['titles']:,} "
        f"options={totals['options']:,} all={sum(totals[key] for key in ('story', 'titles', 'options')):,}"
    )
    return True


def load_task_rows() -> tuple[dict[str, dict], list[str]]:
    if not TASK_INDEX_PATH.exists():
        return {}, [f"missing {TASK_INDEX_PATH.relative_to(ROOT)}"]
    reader = csv.DictReader(TASK_INDEX_PATH.read_text("utf-8-sig").splitlines(), delimiter="\t")
    if reader.fieldnames != list(task_index.COLUMNS):
        return {}, [f"unexpected task index columns: {reader.fieldnames}"]
    rows: dict[str, dict] = {}
    errors: list[str] = []
    for line_number, row in enumerate(reader, 2):
        task_id = row.get("task_id", "")
        if not task_id:
            errors.append(f"task index line {line_number}: missing task_id")
            continue
        if task_id in rows:
            errors.append(f"task index line {line_number}: duplicate task_id {task_id}")
        rows[task_id] = row
    return rows, errors


def expected_ids_for_task(row: dict) -> tuple[list[str], dict[str, str]]:
    source = parse_baseline(row["source_file"])
    source_map = {rid: text for rid, text, _ in source["records"]}
    if row["kind"] == "story":
        low, high = int(row["id_start"]), int(row["id_end"])
        expected = [rid for rid, _, _ in source["records"] if low <= int(rid) <= high]
    else:
        expected = [rid for rid, _, _ in source["records"]]
    return expected, source_map


def parse_submission(path: Path) -> tuple[list[tuple[str, str]], list[str]]:
    errors: list[str] = []
    if not path.exists():
        return [], [f"submission file missing: {path.relative_to(ROOT)}"]
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        return [], [f"not valid UTF-8 ({exc})"]
    if "\x00" in text:
        errors.append("contains NUL byte")
    text = text.replace("\r\n", "\n")
    if "\r" in text:
        errors.append("contains a lone CR character")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if not lines:
        return [], errors + ["file is empty"]
    records: list[tuple[str, str]] = []
    for line_number, line in enumerate(lines, 1):
        if line == "":
            errors.append(f"line {line_number}: blank line is not allowed")
            continue
        match = RECORD_RE.match(line)
        if not match:
            errors.append(f"line {line_number}: expected '[ID] translation'")
            continue
        rid, body = match.group(1), match.group(2)
        if not body.strip():
            errors.append(f"line {line_number}: empty translation")
            continue
        if body != body.strip():
            errors.append(f"line {line_number}: leading or trailing whitespace in translation")
        if "\t" in body or CONTROL_RE.search(body):
            errors.append(f"line {line_number}: tab or control character in translation")
        records.append((rid, body))
    return records, errors


def validate_task(row: dict) -> tuple[bool, list[str]]:
    task_id = row["task_id"]
    expected, source_map = expected_ids_for_task(row)
    if len(expected) != int(row["records"]):
        return False, [f"task index count {row['records']} != source records {len(expected)}"]
    path = ROOT / row["submission_file"]
    records, errors = parse_submission(path)
    if errors:
        return False, errors
    actual_ids = [rid for rid, _ in records]
    if actual_ids != expected:
        missing = len(set(expected) - set(actual_ids))
        extra = len(set(actual_ids) - set(expected))
        reason = f"ID sequence mismatch (expected {len(expected)}, got {len(actual_ids)}, missing {missing}, extra {extra})"
        if sorted(actual_ids) == sorted(expected):
            reason = "IDs are out of source order"
        return False, [reason]

    warnings: list[str] = []
    same_as_source = [rid for rid, body in records if body == source_map.get(rid)]
    kana_lines = [rid for rid, body in records if KANA_RE.search(body)]
    if same_as_source:
        warnings.append(f"{len(same_as_source)} line(s) identical to Japanese source: {', '.join(same_as_source[:5])}")
    if kana_lines:
        warnings.append(f"{len(kana_lines)} line(s) contain kana: {', '.join(kana_lines[:5])}")
    return True, warnings


def report_task(row: dict) -> bool:
    ok, messages = validate_task(row)
    task_id = row["task_id"]
    if ok:
        print(f"[PASS] {task_id} ({row['records']} records) {row['submission_file']}")
        for message in messages:
            print(f"[WARN] {task_id}: {message}")
    else:
        for message in messages[:10]:
            print(f"[FAIL] {task_id}: {message}")
        if len(messages) > 10:
            print(f"[FAIL] {task_id}: ... and {len(messages) - 10} more error(s)")
    return ok


def check_all() -> bool:
    inputs_ok = check_inputs()
    rows, row_errors = load_task_rows()
    if row_errors:
        for error in row_errors:
            print(f"[FAIL] {error}")
        return False
    existing: list[dict] = []
    missing_done: list[str] = []
    for row in rows.values():
        if (ROOT / row["submission_file"]).exists():
            existing.append(row)
        elif row.get("status") == "done":
            missing_done.append(row["task_id"])
    failures = 0
    for row in existing:
        if not report_task(row):
            failures += 1
    for task_id in missing_done:
        print(f"[FAIL] {task_id}: status is done but submission file is missing")
        failures += 1
    known_paths = {(ROOT / row["submission_file"]).resolve() for row in rows.values()}
    stray: list[str] = []
    translations_dir = ROOT / "translations"
    if translations_dir.exists():
        for path in sorted(translations_dir.rglob("*")):
            if path.is_file() and path.resolve() not in known_paths:
                stray.append(str(path.relative_to(ROOT)))
    for rel_path in stray:
        print(f"[WARN] file does not match any task submission path: {rel_path}")
    print(
        f"[SUMMARY] tasks={len(rows)} submissions_present={len(existing)} "
        f"failed={failures} pending_without_submission={len(rows) - len(existing)}"
    )
    return inputs_ok and failures == 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check-inputs", action="store_true", help="verify input hashes, corpus consistency, and task index")
    group.add_argument("--check-task", nargs="+", metavar="TASK_ID", help="validate one or more task submission files")
    group.add_argument("--check-all", action="store_true", help="verify inputs and all existing task submissions")
    args = parser.parse_args(argv)

    if args.check_inputs:
        return 0 if check_inputs() else 1
    if args.check_all:
        return 0 if check_all() else 1
    rows, row_errors = load_task_rows()
    if row_errors:
        for error in row_errors:
            print(f"[FAIL] {error}", file=sys.stderr)
        return 1
    overall_ok = True
    for task_id in args.check_task:
        row = rows.get(task_id)
        if row is None:
            print(f"[FAIL] {task_id}: unknown task id", file=sys.stderr)
            overall_ok = False
            continue
        if not report_task(row):
            overall_ok = False
    return 0 if overall_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
