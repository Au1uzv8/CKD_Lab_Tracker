# -*- coding: utf-8 -*-
"""Inbox scan / grouping / approval workflow. There is no Google Sheet code here."""
from __future__ import annotations

import json
import shutil
from datetime import date as Date
from pathlib import Path
from typing import Any

from config import (
    APPROVED,
    ENGINE_NAME,
    INBOX,
    LAST_SCAN,
    NON_CORE,
    PENDING,
    ROOT,
    RUNTIME,
    STATE,
    UNSUPPORTED,
    VALID,
    ensure_dirs,
)
from ocr_engine import read_image, sha256_file
from parser import fingerprint_for, merge_field_candidates, parse_document
from priority import (
    CORE_TREND_KEYS,
    core_fields_accepted,
    core_fields_unresolved,
    core_keys,
    priority_for,
)
from schema import FIELDS, FIELD_BY_KEY
from store import default_pending, default_state, load_json, log_line, now_iso, save_json
from verdict import score_reading, summarize_verdicts

REJECTED = RUNTIME / "rejected.json"


def load_state() -> dict[str, Any]:
    state = load_json(STATE, default_state())
    if not isinstance(state.get("files"), dict):
        state["files"] = {}
    return state


def load_pending() -> dict[str, Any]:
    pending = load_json(PENDING, default_pending())
    if not isinstance(pending.get("groups"), list):
        pending["groups"] = []
    pending.setdefault("next_record", 1)
    return pending


def load_approved() -> list[dict[str, Any]]:
    data = load_json(APPROVED, [])
    return data if isinstance(data, list) else []


def load_rejected() -> list[dict[str, Any]]:
    data = load_json(REJECTED, [])
    return data if isinstance(data, list) else []


def load_non_core() -> list[dict[str, Any]]:
    data = load_json(NON_CORE, [])
    return data if isinstance(data, list) else []


def image_files() -> list[Path]:
    from config import IMAGE_EXTENSIONS

    if not INBOX.exists():
        return []
    return sorted(p for p in INBOX.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTENSIONS)


def _confidence_summary(group: dict[str, Any]) -> float | None:
    values = [float(meta.get("confidence", 0)) for meta in group.get("field_meta", {}).values()]
    return round(sum(values) / len(values), 3) if values else None


def _refresh_group(group: dict[str, Any]) -> None:
    """Recompute derived item/index fields after any merge or edit."""
    meta_map = group.setdefault("field_meta", {})
    scored = any("accepted" in meta for meta in meta_map.values())
    group["items"] = {
        key: meta["value"] for key, meta in meta_map.items()
        if key in FIELD_BY_KEY and (not scored or meta.get("accepted"))
    }
    reasons: set[str] = set()
    if not group["items"]:
        reasons.add("no_supported_fields")
    if group.get("date_needs_review"):
        reasons.add("date_needs_review")
    if any(meta.get("needs_review") for meta in meta_map.values()):
        reasons.add("field_needs_review")
    group["needs_review_reasons"] = sorted(reasons)
    group["content_fingerprint"] = fingerprint_for(
        group.get("department") or "", group.get("date"), group["items"]
    )
    if group.get("date") and not group.get("date_ambiguous"):
        group["group_key"] = "visit:%s:%s" % (group.get("department"), group.get("date"))
    else:
        group["group_key"] = "content:%s" % group["content_fingerprint"]
    group["conflict_keys"] = sorted(
        key for key, meta in meta_map.items() if meta.get("conflict_values") or "conflicting_values" in meta.get("reasons", [])
    )
    group["mean_confidence"] = _confidence_summary(group)
    group["value_verdicts"] = summarize_verdicts(meta_map)
    group["core_keys"] = core_keys(meta_map)
    group["priority_map"] = {key: priority_for(key) for key in meta_map}
    group["core_ready"] = core_fields_accepted(meta_map)
    group["auto_value_ready"] = group["core_ready"]
    group["core_unresolved"] = core_fields_unresolved(meta_map)
    group["updated_at"] = now_iso()


def _merge_group_payload(group: dict[str, Any], draft: dict[str, Any], filename: str, image_hash: str) -> None:
    for key, meta in draft.get("field_meta", {}).items():
        meta = dict(meta)
        meta["source_files"] = [filename]
        meta["source_hashes"] = [image_hash]
        incoming = {key: meta}
        merge_field_candidates(group["field_meta"], incoming)

    group["source_files"] = sorted(set(group.get("source_files", [])) | {filename})
    group["source_hashes"] = sorted(set(group.get("source_hashes", [])) | {image_hash})
    details = group.setdefault("source_details", [])
    if not any(item.get("name") == filename and item.get("sha256") == image_hash for item in details):
        details.append({"name": filename, "sha256": image_hash, "engine": ENGINE_NAME})

    date_candidates = group.setdefault("date_candidates", [])
    existing_date_keys = {
        (item.get("date"), item.get("raw"), item.get("context"))
        for item in date_candidates
    }
    for item in draft.get("date_candidates", []):
        key = (item.get("date"), item.get("raw"), item.get("context"))
        if key not in existing_date_keys:
            date_candidates.append(item)
            existing_date_keys.add(key)

    raw_text = group.setdefault("raw_text", "")
    block = "--- %s ---\n%s" % (filename, draft.get("raw_text", ""))
    if block not in raw_text:
        group["raw_text"] = (raw_text + "\n" + block).strip()
    group["date_needs_review"] = bool(group.get("date_needs_review") or draft.get("date_needs_review"))
    group["date_ambiguous"] = bool(group.get("date_ambiguous") or draft.get("date_ambiguous"))
    _refresh_group(group)


def _new_group(pending: dict[str, Any], draft: dict[str, Any], filename: str, image_hash: str) -> dict[str, Any]:
    record_id = "lab-%03d" % int(pending.get("next_record", 1))
    pending["next_record"] = int(pending.get("next_record", 1)) + 1
    group = {
        "id": record_id,
        "status": "PENDING",
        "department": draft.get("department"),
        "date": draft.get("date"),
        "date_kind": draft.get("date_kind"),
        "date_needs_review": bool(draft.get("date_needs_review")),
        "date_ambiguous": bool(draft.get("date_ambiguous")),
        "date_candidates": draft.get("date_candidates", []),
        "items": {},
        "field_meta": {},
        "raw_text": "",
        "source_files": [],
        "source_hashes": [],
        "source_details": [],
        "needs_review_reasons": [],
        "review_note": "",
        "created_at": now_iso(),
        "updated_at": now_iso(),
    }
    _merge_group_payload(group, draft, filename, image_hash)
    if draft.get("date"):
        group["group_key"] = "visit:%s:%s" % (group.get("department"), group.get("date"))
    else:
        group["group_key"] = "content:%s" % group.get("content_fingerprint")
    return group


def upsert_group(pending: dict[str, Any], draft: dict[str, Any], filename: str, image_hash: str) -> tuple[str, bool]:
    """Insert or merge one image's parsed draft. Returns (record_id, created)."""
    if not draft.get("items"):
        return "", False

    key = None
    if draft.get("date") and not draft.get("date_ambiguous"):
        key = "visit:%s:%s" % (draft.get("department"), draft.get("date"))
    else:
        fp = fingerprint_for(draft.get("department") or "", draft.get("date"), draft["items"])
        key = "content:%s" % fp

    for group in pending["groups"]:
        if group.get("group_key") == key and group.get("status") == "PENDING":
            _merge_group_payload(group, draft, filename, image_hash)
            return group["id"], False

    group = _new_group(pending, draft, filename, image_hash)
    pending["groups"].append(group)
    return group["id"], True


def merge_duplicate_groups(pending: dict[str, Any], state: dict[str, Any]) -> int:
    """Merge groups whose canonical content fingerprint is identical."""
    groups = pending.get("groups", [])
    keep_by_fp: dict[str, dict[str, Any]] = {}
    kept: list[dict[str, Any]] = []
    removed = 0
    for group in sorted(groups, key=lambda item: item.get("id", "")):
        fp = group.get("content_fingerprint")
        if fp and fp in keep_by_fp:
            keeper = keep_by_fp[fp]
            for key, meta in group.get("field_meta", {}).items():
                incoming = {key: dict(meta)}
                merge_field_candidates(keeper.get("field_meta", {}), incoming)
            keeper["source_files"] = sorted(set(keeper.get("source_files", [])) | set(group.get("source_files", [])))
            keeper["source_hashes"] = sorted(set(keeper.get("source_hashes", [])) | set(group.get("source_hashes", [])))
            existing_detail = {
                (item.get("name"), item.get("sha256")) for item in keeper.get("source_details", [])
            }
            for item in group.get("source_details", []):
                if (item.get("name"), item.get("sha256")) not in existing_detail:
                    keeper.setdefault("source_details", []).append(item)
                    existing_detail.add((item.get("name"), item.get("sha256")))
            for image_hash in group.get("source_hashes", []):
                entry = state.get("files", {}).get(image_hash)
                if entry:
                    entry["record_id"] = keeper["id"]
            _refresh_group(keeper)
            removed += 1
            continue
        if fp:
            keep_by_fp[fp] = group
        kept.append(group)
    pending["groups"] = kept
    return removed


def _apply_batch_context_date(
    pending: dict[str, Any],
    batch_hashes: set[str],
    candidates: list[dict[str, Any]],
) -> dict[str, Any]:
    """Use one reliable date from a same-day batch for all groups produced by that batch."""
    allowed_kinds = {"report", "test", "service", "generic-date"}
    usable = [
        item for item in candidates
        if item.get("date") and item.get("kind") in allowed_kinds
    ]
    if not usable:
        return {"status": "no_date_evidence", "assigned": [], "conflicts": []}
    top_score = max(item.get("score", 0) for item in usable)
    top = [item for item in usable if item.get("score", 0) == top_score]
    top_dates = sorted({item["date"] for item in top})
    if len(top_dates) > 1:
        return {
            "status": "multiple_batch_dates",
            "dates": top_dates,
            "assigned": [],
            "conflicts": [],
        }
    batch_date = top_dates[0]
    evidence = next(item for item in top if item["date"] == batch_date)
    assigned: list[str] = []
    conflicts: list[str] = []
    for group in pending.get("groups", []):
        if not (set(group.get("source_hashes", [])) & batch_hashes):
            continue
        current = group.get("date")
        if current and current != batch_date:
            group["date_needs_review"] = True
            group["batch_date"] = batch_date
            group["batch_date_conflict"] = {"existing": current, "batch": batch_date}
            conflicts.append(group.get("id"))
            _refresh_group(group)
            continue
        if not current or group.get("date_needs_review"):
            group["date"] = batch_date
            group["date_kind"] = "batch_context"
            group["date_source"] = "batch_context"
            group["date_needs_review"] = False
            group["date_ambiguous"] = False
            group["batch_date_evidence"] = {
                "date": batch_date,
                "kind": evidence.get("kind"),
                "score": evidence.get("score"),
                "context": evidence.get("context"),
                "line_index": evidence.get("line_index"),
            }
            assigned.append(group.get("id"))
            _refresh_group(group)
    return {
        "status": "assigned" if assigned else ("conflict" if conflicts else "no_change"),
        "batch_date": batch_date,
        "evidence": {
            "kind": evidence.get("kind"),
            "context": evidence.get("context"),
            "line_index": evidence.get("line_index"),
        },
        "assigned": assigned,
        "conflicts": conflicts,
    }


def scan_inbox(recheck: bool = False, auto_verdict: bool = True) -> dict[str, Any]:
    """OCR new images and put drafts into a local review queue. No Sheet calls."""
    ensure_dirs()
    state = load_state()
    pending = load_pending()
    started = now_iso()
    summary = {
        "started_at": started,
        "engine": ENGINE_NAME,
        "inbox_files": 0,
        "new_scanned": 0,
        "with_fields": 0,
        "no_fields": 0,
        "errors": 0,
        "pending_groups": 0,
        "duplicate_groups_merged": 0,
    }
    files = image_files()
    summary["inbox_files"] = len(files)
    errors: list[dict[str, str]] = []
    batch_hashes: set[str] = set()
    batch_candidates: list[dict[str, Any]] = []
    for index, path in enumerate(files, 1):
        try:
            image_hash = sha256_file(path)
        except OSError as exc:
            summary["errors"] += 1
            errors.append({"name": path.name, "error": "cannot hash: %s" % exc})
            continue
        entry = state["files"].get(image_hash)
        names = []
        if entry:
            names = list(entry.get("names") or [])
            if path.name not in names:
                names.append(path.name)
                entry["names"] = names
            status = str(entry.get("status") or "")
            if status in {"PENDING", "APPROVED", "MOVED", "NON_CORE"}:
                continue
            if status in {"NO_FIELDS", "REJECTED", "ERROR"} and not recheck:
                continue
        else:
            names = [path.name]

        try:
            doc = read_image(path)
            draft = parse_document(doc.get("lines", []))
            summary["new_scanned"] += 1
            batch_hashes.add(image_hash)
            batch_candidates.extend(draft.get("date_candidates", []))
            if not draft.get("items"):
                state["files"][image_hash] = {
                    "names": names,
                    "status": "NO_FIELDS",
                    "record_id": None,
                    "processed_at": now_iso(),
                    "engine": ENGINE_NAME,
                    "date": draft.get("date"),
                }
                summary["no_fields"] += 1
                continue

            draft["source_file"] = path.name
            draft["source_hash"] = image_hash
            draft["engine"] = ENGINE_NAME
            record_id, created = upsert_group(pending, draft, path.name, image_hash)
            state["files"][image_hash] = {
                "names": names,
                "status": "PENDING",
                "record_id": record_id,
                "processed_at": now_iso(),
                "engine": ENGINE_NAME,
                "date": draft.get("date"),
                "department": draft.get("department"),
                "created_group": created,
            }
            summary["with_fields"] += 1
            log_line("SCAN %s %s -> %s items=%d" % (record_id, path.name, draft.get("date"), len(draft["items"])))
        except Exception as exc:  # one bad image must not abort the whole batch
            summary["errors"] += 1
            message = "%s: %s" % (type(exc).__name__, str(exc)[:240])
            errors.append({"name": path.name, "error": message})
            state["files"][image_hash] = {
                "names": names,
                "status": "ERROR",
                "record_id": None,
                "processed_at": now_iso(),
                "error": message,
            }
            log_line("ERROR %s %s" % (path.name, message))
        if index % 25 == 0:
            print("... %d/%d" % (index, len(files)), flush=True)

    summary["duplicate_groups_merged"] = merge_duplicate_groups(pending, state)
    # A group can be approved earlier; keep state links consistent after duplicate merges.
    for group in pending.get("groups", []):
        for image_hash in group.get("source_hashes", []):
            entry = state.setdefault("files", {}).setdefault(image_hash, {})
            entry["record_id"] = group.get("id")
            if entry.get("status") not in {"APPROVED", "MOVED"}:
                entry["status"] = "PENDING"

    summary["batch_context"] = _apply_batch_context_date(
        pending, batch_hashes, batch_candidates
    )
    state["runs"] = int(state.get("runs", 0)) + 1
    state["last_run_at"] = now_iso()
    summary["pending_groups"] = len(pending["groups"])
    summary["finished_at"] = now_iso()
    summary["errors_detail"] = errors[:20]
    save_json(PENDING, pending)
    save_json(STATE, state)
    if auto_verdict:
        auto_result = apply_auto_verdicts(reassess=True, auto_approve=True)
        summary["auto_verdict"] = auto_result
        summary["pending_groups"] = auto_result["pending_groups_after"]
        summary["auto_approved_groups"] = len(auto_result["auto_approved_groups"])
        summary["finished_at"] = now_iso()
    save_json(LAST_SCAN, summary)
    return summary


def find_group(pending: dict[str, Any], record_id: str) -> dict[str, Any] | None:
    for group in pending.get("groups", []):
        if group.get("id") == record_id:
            return group
    return None


def _set_field_verdict(meta: dict[str, Any], verdict: dict[str, Any]) -> None:
    meta["context_verdict"] = verdict
    meta["verdict"] = verdict["verdict"]
    meta["accepted"] = bool(verdict["accepted"])
    meta["verdict_score"] = verdict["score"]
    meta["needs_review"] = not bool(verdict["accepted"])


def _reassess_field_from_crops(
    group: dict[str, Any],
    key: str,
    meta: dict[str, Any],
    parsed_sources: dict[str, dict[str, Any] | None],
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """Second-pass crop OCR for one field. Returns (metadata, reassessment info)."""
    from recheck import recheck_numeric_crop

    field = FIELD_BY_KEY.get(key)
    if field is None:
        return meta, None
    attempts: list[dict[str, Any]] = []
    usable: list[dict[str, Any]] = []
    for name in group.get("source_files", []):
        path = INBOX / name
        parsed = parsed_sources.get(name)
        if parsed is None:
            continue
        candidate = parsed.get("field_meta", {}).get(key)
        if not candidate:
            continue
        result = recheck_numeric_crop(
            path,
            candidate.get("source_value_box"),
            field,
            reference_range=candidate.get("reference_range") or meta.get("reference_range"),
        )
        if not result.get("ok") or not result.get("candidate"):
            attempts.append({"file": name, "error": result.get("error")})
            continue
        crop = result["candidate"]
        if not crop.get("valid_scale") or not crop.get("decimal_ok"):
            attempts.append({"file": name, "rejected": crop.get("value"), "raw_ocr": result.get("raw_ocr", "")})
            continue
        attempt = {
            "file": name,
            "value": crop.get("value"),
            "raw_ocr": result.get("raw_ocr", ""),
            "selection_score": crop.get("selection_score"),
            "confidence": result.get("confidence"),
            "ambiguous": result.get("ambiguous"),
            "candidate": crop,
        }
        attempts.append({k: v for k, v in attempt.items() if k != "candidate"})
        if not result.get("ambiguous"):
            usable.append(attempt)
    if not usable:
        return meta, {"attempts": attempts[:8], "accepted": False, "reason": "no_unambiguous_crop"}
    distinct_crop_values = {round(float(item["value"]), 6) for item in usable}
    if len(distinct_crop_values) > 1:
        return meta, {
            "attempts": attempts[:8],
            "accepted": False,
            "reason": "conflicting_crop_values",
            "distinct_values": sorted(distinct_crop_values),
        }
    usable.sort(
        key=lambda item: (float(item.get("selection_score", 0)), float(item.get("confidence", 0))),
        reverse=True,
    )
    best = usable[0]
    old_snapshot = {
        "value": meta.get("value"),
        "raw_token": meta.get("raw_token"),
        "repaired_token": meta.get("repaired_token"),
        "confidence": meta.get("confidence"),
        "reasons": list(meta.get("reasons") or []),
    }
    same = abs(float(best["value"]) - float(meta.get("value", 0))) < 1e-9
    new_meta = dict(meta)
    new_meta.pop("conflict_values", None)
    new_meta.update(
        {
            "value": best["value"],
            "raw_value": best["candidate"].get("value", best["value"]),
            "raw_token": best["candidate"].get("raw_token", old_snapshot["raw_token"]),
            "repaired_token": best["candidate"].get("repaired_token")
            or ("%.6g" % float(best["value"])),
            "confidence": float(best.get("confidence") or meta.get("confidence") or 0),
            "reasons": list(best["candidate"].get("reasons") or []),
            "source_value_box": meta.get("source_value_box"),
            "reassessment": {
                "source": "crop-recheck-v1",
                "before": old_snapshot,
                "after": {
                    "value": best["value"],
                    "raw_ocr": best.get("raw_ocr"),
                    "raw_token": best["candidate"].get("raw_token"),
                    "repaired_token": best["candidate"].get("repaired_token"),
                    "reasons": best["candidate"].get("reasons", []),
                    "selection_score": best.get("selection_score"),
                    "contrast": "same" if same else "changed",
                },
                "attempts": attempts[:8],
            },
        }
    )
    return new_meta, new_meta["reassessment"]


def apply_auto_verdicts(*, reassess: bool = True, auto_approve: bool = True) -> dict[str, Any]:
    """Score pending fields with context, reassess weak readings, then auto-approve ready visits.

    No Google Sheet write exists here. Groups without a clear medical date remain
    pending even when all their values pass; the date is a separate required fact.
    """
    ensure_dirs()
    pending = load_pending()
    stats = {
        "fields_scored": 0,
        "fields_reassessed": 0,
        "fields_changed": 0,
        "auto_accepted_fields": 0,
        "unresolved_fields": 0,
        "skipped_low_priority_fields": 0,
        "auto_approved_groups": [],
        "unresolved_groups": [],
        "date_waiting_groups": [],
        "non_core_groups": [],
        "non_core_groups_archived": [],
        "auto_approval_errors": [],
        "value_passed_files_moved": [],
        "value_passed_files_skipped": [],
    }
    for group in pending.get("groups", []):
        meta_map = group.setdefault("field_meta", {})
        parsed_sources: dict[str, dict[str, Any] | None] = {}
        if reassess and any(
            not meta.get("accepted", False) and key in CORE_TREND_KEYS
            for key, meta in meta_map.items()
        ):
            for name in group.get("source_files", []):
                path = INBOX / name
                if not path.exists():
                    parsed_sources[name] = None
                    continue
                try:
                    doc = read_image(path)
                    parsed_sources[name] = parse_document(doc.get("lines", []))
                except Exception:
                    parsed_sources[name] = None

        for key, meta in list(meta_map.items()):
            field = FIELD_BY_KEY.get(key)
            if field is None:
                continue
            verdict = score_reading(field, meta)
            stats["fields_scored"] += 1
            if reassess and not verdict["accepted"] and key in CORE_TREND_KEYS:
                new_meta, reassessment = _reassess_field_from_crops(group, key, meta, parsed_sources)
                if reassessment is not None:
                    stats["fields_reassessed"] += 1
                    if abs(float(new_meta.get("value", 0)) - float(meta.get("value", 0))) >= 1e-9:
                        stats["fields_changed"] += 1
                    meta_map[key] = new_meta
                    meta = new_meta
                    meta.setdefault("reassessment", reassessment)
                    if reassessment.get("after"):
                        verdict = score_reading(field, meta, confirmed=True)
                    else:
                        verdict = score_reading(field, meta)
                else:
                    verdict = score_reading(field, meta)
            if not verdict["accepted"]:
                if key in CORE_TREND_KEYS:
                    if reassess:
                        verdict["verdict"] = "UNRESOLVED"
                    stats["unresolved_fields"] += 1
                else:
                    verdict["verdict"] = "SKIPPED_LOW_PRIORITY"
                    stats["skipped_low_priority_fields"] += 1
            else:
                stats["auto_accepted_fields"] += 1
            _set_field_verdict(meta, verdict)
            meta["blocking"] = key in CORE_TREND_KEYS and not verdict["accepted"]
            if not verdict["accepted"] and key not in CORE_TREND_KEYS:
                meta["needs_review"] = False

        _refresh_group(group)
        if not group.get("core_keys"):
            stats["non_core_groups"].append(group.get("id"))
        elif group.get("core_ready"):
            if group.get("date") and not group.get("date_needs_review"):
                pass
            else:
                stats["date_waiting_groups"].append(group.get("id"))
        else:
            stats["unresolved_groups"].append(group.get("id"))

    save_json(PENDING, pending)

    if auto_approve:
        archive_result = archive_non_core_groups()
        stats["non_core_groups_archived"] = archive_result["archived"]
        stats["non_core_files_moved"] = archive_result["files_moved"]
        # Re-read the saved pending file inside approve_group for each visit.
        for group in pending.get("groups", []):
            if not (group.get("auto_value_ready") and group.get("date") and not group.get("date_needs_review")):
                continue
            try:
                result = approve_group(
                    group["id"],
                    note="Auto verdict: all fields accepted by context-verdict-v2",
                    approved_by="auto-context-verdict-v2",
                    approval_mode="auto",
                )
                stats["auto_approved_groups"].append(
                    {"id": group["id"], "moved": len(result["move"]["moved"])}
                )
            except ValueError as exc:
                stats["auto_approval_errors"].append({"id": group.get("id"), "error": str(exc)})
        # Remaining pending visits may still need a date. Once all their values
        # pass, archive the source images in LAB_VALID now to separate the
        # date-only queue from real value work. The visit remains pending.
        file_move = move_value_passed_files()
        stats["value_passed_files_moved"] = file_move["moved"]
        stats["value_passed_files_skipped"] = file_move["skipped"]
    # Remove IDs that were auto-approved from waiting/unresolved summaries.
    approved_ids = {item["id"] for item in stats["auto_approved_groups"]}
    stats["date_waiting_groups"] = [x for x in stats["date_waiting_groups"] if x not in approved_ids]
    stats["unresolved_groups"] = [x for x in stats["unresolved_groups"] if x not in approved_ids]
    stats["pending_groups_after"] = len(load_pending().get("groups", []))
    stats["approved_groups_after"] = len(load_approved())
    log_line(
        "AUTO_VERDICT scored=%d reassessed=%d changed=%d accepted=%d unresolved_core=%d skipped_low=%d non_core=%d auto_approved=%d moved_for_date_pending=%d pending=%d"
        % (
            stats["fields_scored"], stats["fields_reassessed"], stats["fields_changed"],
            stats["auto_accepted_fields"], stats["unresolved_fields"],
            stats["skipped_low_priority_fields"], len(stats.get("non_core_groups_archived", [])),
            len(stats["auto_approved_groups"]), len(stats.get("value_passed_files_moved", [])),
            stats["pending_groups_after"],
        )
    )
    return stats


def _update_state_for_group(state: dict[str, Any], group: dict[str, Any], status: str) -> None:
    for image_hash in group.get("source_hashes", []):
        entry = state.setdefault("files", {}).setdefault(image_hash, {})
        entry["record_id"] = group.get("id")
        entry["status"] = status
        if status in {"REJECTED", "APPROVED"}:
            entry["reviewed_at"] = now_iso()


def move_files_for_group(group: dict[str, Any], state: dict[str, Any]) -> dict[str, Any]:
    """Move an approved group's source images to LAB_VALID, updating state on success."""
    moved: list[str] = []
    skipped: list[str] = []
    missing: list[str] = []
    ensure_dirs()
    for detail in group.get("source_details", []):
        name = detail.get("name") or ""
        image_hash = detail.get("sha256") or ""
        source = INBOX / name
        destination = VALID / name
        if destination.exists():
            if image_hash and sha256_file(destination) == image_hash:
                skipped.append(name)
                entry = state.get("files", {}).get(image_hash)
                if entry:
                    entry["status"] = "MOVED"
                    entry["moved_at"] = now_iso()
                continue
            destination = VALID / ("%s_%s" % (image_hash[:8], name))
        if not source.exists():
            if destination.exists():
                skipped.append(name)
                continue
            missing.append(name)
            continue
        shutil.move(str(source), str(destination))
        moved.append(destination.name)
        entry = state.get("files", {}).get(image_hash)
        if entry:
            entry["status"] = "MOVED"
            entry["moved_at"] = now_iso()
            entry["valid_name"] = destination.name
    return {"moved": moved, "skipped": skipped, "missing": missing}


def move_value_passed_files() -> dict[str, Any]:
    """Move images whose values passed the verdict, even while their date is still pending.

    The visit remains in pending.json until its date is complete. Moving the
    source image to LAB_VALID separates "needs a date" from "needs value work".
    """
    ensure_dirs()
    state = load_state()
    pending = load_pending()
    moved: list[str] = []
    skipped: list[str] = []
    missing: list[str] = []
    for group in pending.get("groups", []):
        if not group.get("auto_value_ready"):
            continue
        group_moved: list[str] = []
        for detail in group.get("source_details", []):
            name = detail.get("name") or ""
            image_hash = detail.get("sha256") or ""
            source = INBOX / name
            destination = VALID / name
            if destination.exists():
                if image_hash and sha256_file(destination) == image_hash:
                    skipped.append(name)
                    entry = state.get("files", {}).get(image_hash)
                    if entry and entry.get("status") != "MOVED":
                        entry["file_location"] = "LAB_VALID"
                continue
            if not source.exists():
                missing.append(name)
                continue
            shutil.move(str(source), str(destination))
            moved.append(destination.name)
            group_moved.append(destination.name)
            entry = state.get("files", {}).get(image_hash)
            if entry:
                entry["file_location"] = "LAB_VALID"
                entry["moved_for_value_verdict_at"] = now_iso()
        if group_moved:
            group["files_moved_for_verdict"] = sorted(
                set(group.get("files_moved_for_verdict", [])) | set(group_moved)
            )
    save_json(PENDING, pending)
    save_json(STATE, state)
    return {"moved": moved, "skipped": skipped, "missing": missing}


def archive_non_core_groups() -> dict[str, Any]:
    """Remove groups with no core-trend field from pending and keep them in a local archive."""
    ensure_dirs()
    pending = load_pending()
    state = load_state()
    archive = load_non_core()
    keep: list[dict[str, Any]] = []
    archived_ids: list[str] = []
    moved_all: list[str] = []
    for group in pending.get("groups", []):
        if core_keys(group.get("field_meta", {})):
            keep.append(group)
            continue
        group["status"] = "NON_CORE_ARCHIVED"
        group["archived_at"] = now_iso()
        group["archive_reason"] = "no_core_trend_fields"
        move_result = move_files_for_group(group, state)
        group["move_result"] = move_result
        for image_hash in group.get("source_hashes", []):
            entry = state.setdefault("files", {}).setdefault(image_hash, {})
            entry["status"] = "NON_CORE"
            entry["file_location"] = "LAB_VALID"
            entry["record_id"] = group.get("id")
            entry["archived_at"] = group["archived_at"]
        moved_all.extend(move_result["moved"])
        archive.append(group)
        archived_ids.append(group.get("id"))
    if archived_ids:
        pending["groups"] = keep
        save_json(PENDING, pending)
        save_json(STATE, state)
        save_json(NON_CORE, archive)
    return {"archived": archived_ids, "files_moved": moved_all}


def archive_unsupported_files() -> dict[str, Any]:
    """Move scanned NO_FIELDS images out of LAB_INBOX so the inbox is ready for a new batch."""
    ensure_dirs()
    state = load_state()
    moved: list[str] = []
    skipped: list[str] = []
    for path in image_files():
        image_hash = sha256_file(path)
        entry = state.get("files", {}).get(image_hash)
        if not entry or entry.get("status") != "NO_FIELDS":
            continue
        destination = UNSUPPORTED / path.name
        if destination.exists():
            if sha256_file(destination) == image_hash:
                path.unlink()
                skipped.append(path.name)
                continue
            destination = UNSUPPORTED / ("%s_%s" % (image_hash[:8], path.name))
        shutil.move(str(path), str(destination))
        moved.append(destination.name)
        entry["status"] = "UNSUPPORTED_ARCHIVED"
        entry["file_location"] = "LAB_UNSUPPORTED"
        entry["unsupported_archived_at"] = now_iso()
    save_json(STATE, state)
    return {"moved": moved, "skipped": skipped}


def _merge_group_into_approved(group: dict[str, Any], target: dict[str, Any], state: dict[str, Any]) -> dict[str, Any]:
    """Merge a complementary panel into the already-approved visit for the same date."""
    accepted = {
        key: meta for key, meta in group.get("field_meta", {}).items()
        if meta.get("accepted", True)
    }
    conflicts = []
    for key, meta in accepted.items():
        existing = target.get("field_meta", {}).get(key)
        if existing and abs(float(existing["value"]) - float(meta["value"])) >= 1e-9:
            conflicts.append(key)
    if conflicts:
        raise ValueError(
            "ไม่สามารถรวมกับรายการที่อนุมัติแล้วได้ เพราะค่าขัดแย้งกัน: %s" % ", ".join(sorted(conflicts))
        )
    target_fields = target.setdefault("field_meta", {})
    for meta in target_fields.values():
        # An already-approved field remains accepted when another panel is merged in.
        meta.setdefault("accepted", True)
    for key, meta in accepted.items():
        merge_field_candidates(target_fields, {key: dict(meta)})
    target["source_files"] = sorted(set(target.get("source_files", [])) | set(group.get("source_files", [])))
    target["source_hashes"] = sorted(set(target.get("source_hashes", [])) | set(group.get("source_hashes", [])))
    target_details = target.setdefault("source_details", [])
    seen_details = {(item.get("name"), item.get("sha256")) for item in target_details}
    for item in group.get("source_details", []):
        key = (item.get("name"), item.get("sha256"))
        if key not in seen_details:
            target_details.append(item)
            seen_details.add(key)
    target.setdefault("merge_history", []).append(
        {
            "from_id": group.get("id"),
            "date": group.get("date"),
            "fields": sorted(accepted),
            "merged_at": now_iso(),
        }
    )
    _refresh_group(target)
    for image_hash in group.get("source_hashes", []):
        entry = state.setdefault("files", {}).setdefault(image_hash, {})
        entry["status"] = "MOVED"
        entry["record_id"] = target.get("id")
        entry["file_location"] = "LAB_VALID"
        entry["merged_into"] = target.get("id")
        entry["merged_at"] = now_iso()
    return target


def approve_group(
    record_id: str,
    note: str = "",
    *,
    approved_by: str = "local-reviewer",
    approval_mode: str = "manual",
) -> dict[str, Any]:
    pending = load_pending()
    state = load_state()
    approved = load_approved()
    group = find_group(pending, record_id)
    if not group:
        raise ValueError("ไม่พบรายการ %s ในคิวรอตรวจ" % record_id)
    if not group.get("items"):
        raise ValueError("รายการ %s ไม่มีค่าที่รองรับ" % record_id)
    if not group.get("date"):
        raise ValueError("รายการ %s ยังไม่มีวันที่ตรวจ กรุณาใช้ --set-date ก่อน" % record_id)
    if group.get("date_needs_review"):
        raise ValueError("รายการ %s ยังมีวันที่ต้องตรวจสอบ กรุณาใช้ --set-date เพื่อยืนยัน" % record_id)

    target = next(
        (
            other for other in approved
            if other.get("date") == group.get("date")
            and other.get("department") == group.get("department")
        ),
        None,
    )
    if target is not None:
        move_result = move_files_for_group(group, state)
        target = _merge_group_into_approved(group, target, state)
        pending["groups"] = [item for item in pending.get("groups", []) if item.get("id") != record_id]
        save_json(APPROVED, approved)
        save_json(PENDING, pending)
        save_json(STATE, state)
        log_line("MERGE %s -> %s date=%s fields=%d" % (
            record_id, target.get("id"), group.get("date"), len(group.get("items", {}))
        ))
        return {"group": target, "move": move_result, "merged": True}

    group["status"] = "APPROVED"
    group["approved_at"] = now_iso()
    group["approved_by"] = approved_by
    group["approval_mode"] = approval_mode
    group["review_note"] = note or group.get("review_note") or ""
    _update_state_for_group(state, group, "APPROVED")
    approved.append(group)
    pending["groups"] = [item for item in pending.get("groups", []) if item.get("id") != record_id]
    move_result = move_files_for_group(group, state)
    group["move_result"] = move_result
    save_json(APPROVED, approved)
    save_json(PENDING, pending)
    save_json(STATE, state)
    log_line("APPROVE %s date=%s items=%d moved=%d missing=%d" % (
        record_id, group.get("date"), len(group.get("items", {})), len(move_result["moved"]), len(move_result["missing"])
    ))
    return {"group": group, "move": move_result}


def _restore_value_passed_files(group: dict[str, Any], state: dict[str, Any]) -> None:
    """A rejected date-pending visit must not leave its images in LAB_VALID."""
    for detail in group.get("source_details", []):
        name = detail.get("name") or ""
        image_hash = detail.get("sha256") or ""
        source = VALID / name
        destination = INBOX / name
        if not source.exists():
            continue
        if destination.exists():
            if image_hash and sha256_file(destination) == image_hash:
                continue
            destination = INBOX / ("%s_%s" % (image_hash[:8], name))
        shutil.move(str(source), str(destination))
        entry = state.get("files", {}).get(image_hash)
        if entry:
            entry["file_location"] = "LAB_INBOX"
            entry.pop("moved_for_value_verdict_at", None)


def reject_group(record_id: str, note: str = "") -> dict[str, Any]:
    pending = load_pending()
    state = load_state()
    rejected = load_rejected()
    group = find_group(pending, record_id)
    if not group:
        raise ValueError("ไม่พบรายการ %s ในคิวรอตรวจ" % record_id)
    group = dict(group)
    group["status"] = "REJECTED"
    group["rejected_at"] = now_iso()
    group["rejected_by"] = "local-reviewer"
    group["review_note"] = note or ""
    group.pop("approved_at", None)
    group.pop("approved_by", None)
    _restore_value_passed_files(group, state)
    _update_state_for_group(state, group, "REJECTED")
    rejected.append(group)
    pending["groups"] = [item for item in pending.get("groups", []) if item.get("id") != record_id]
    save_json(REJECTED, rejected)
    save_json(PENDING, pending)
    save_json(STATE, state)
    log_line("REJECT %s note=%s" % (record_id, note[:120]))
    return group


def set_group_date(record_id: str, date_iso: str) -> dict[str, Any]:
    pending = load_pending()
    approved = load_approved()
    group = find_group(pending, record_id)
    if not group:
        raise ValueError("ไม่พบรายการ %s ในคิวรอตรวจ" % record_id)
    try:
        parsed = Date.fromisoformat(date_iso)
    except ValueError as exc:
        raise ValueError("วันที่ต้องอยู่ในรูปแบบ YYYY-MM-DD") from exc
    if parsed.year < 2000 or parsed > Date.today():
        raise ValueError("วันที่อยู่นอกช่วงที่สมเหตุสมผลสำหรับการนำร่อง")
    for other in pending.get("groups", []):
        if other.get("id") != record_id and other.get("date") == date_iso and other.get("department") == group.get("department"):
            raise ValueError("วันที่และแผนกซ้ำกับรายการ %s กรุณาอนุมัติ/ปฏิเสธรายการนั้นก่อน" % other.get("id"))
    group["date"] = date_iso
    group["date_kind"] = "reviewer"
    group["date_source"] = "manual-review"
    group["date_needs_review"] = False
    group["date_ambiguous"] = False
    group["group_key"] = "visit:%s:%s" % (group.get("department"), date_iso)
    _refresh_group(group)
    save_json(PENDING, pending)
    log_line("SET_DATE %s %s" % (record_id, date_iso))
    return group


def publish_approved() -> dict[str, Any]:
    """Export only approved records to JSON/JS/CSV. This is a local file export."""
    from config import EXPORT

    ensure_dirs()
    approved = load_approved()
    # The same canonical visit must not appear twice even if approved via a manual date.
    unique: list[dict[str, Any]] = []
    seen: set[str] = set()
    duplicate_ids: list[str] = []
    for group in approved:
        fingerprint = group.get("content_fingerprint") or fingerprint_for(
            group.get("department") or "", group.get("date"), group.get("items", {})
        )
        if fingerprint in seen:
            duplicate_ids.append(group.get("id", ""))
            continue
        seen.add(fingerprint)
        unique.append(group)

    generated = now_iso()
    records = []
    for group in unique:
        meta_out: dict[str, Any] = {}
        for key, meta in group.get("field_meta", {}).items():
            meta_out[key] = {
                "value": meta.get("value"),
                "unit": meta.get("unit"),
                "confidence": meta.get("confidence"),
                "reviewed": True,
                "needs_review": False,
                "verdict": meta.get("verdict"),
                "score": meta.get("verdict_score"),
                "verdict_version": (meta.get("context_verdict") or {}).get("verdict_version"),
                "unresolved": (meta.get("context_verdict") or {}).get("unresolved", []),
                "ocr_flags": meta.get("reasons", []),
                "reasons": meta.get("reasons", []),
                "reference_range": meta.get("reference_range"),
                "source_files": meta.get("source_files", []),
            }
        records.append(
            {
                "id": group.get("id"),
                "date": group.get("date"),
                "department": group.get("department"),
                "note": group.get("review_note") or "OCR นำร่อง (อนุมัติบนเครื่องแล้ว)",
                "items": group.get("items", {}),
                "field_meta": meta_out,
                "source_files": group.get("source_files", []),
                "approved_at": group.get("approved_at"),
                "approved_by": group.get("approved_by"),
                "approval_mode": group.get("approval_mode", "manual"),
                "content_fingerprint": group.get("content_fingerprint"),
                "pilot": True,
                "sheet_synced": False,
            }
        )
    payload = {
        "schema": "lab-ocr-approved-1",
        "generated_at": generated,
        "source": "local LAB_TOOLS review; Google Sheet is not modified",
        "records": records,
        "duplicate_ids_skipped": duplicate_ids,
    }
    (EXPORT / "lab-ocr-approved.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    js_path = ROOT / "assets" / "data" / "lab-ocr-approved.js"
    js_path.parent.mkdir(parents=True, exist_ok=True)
    js_path.write_text(
        "/* Generated locally by LAB_TOOLS. Gitignored: may contain health data. */\n"
        "window.LAB_OCR_APPROVED = " + json.dumps(payload, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )
    csv_path = EXPORT / "lab-ocr-approved.csv"
    _write_csv(csv_path, unique)
    log_line("PUBLISH approved=%d unique=%d duplicates=%d" % (len(approved), len(unique), len(duplicate_ids)))
    return {
        "json": str(EXPORT / "lab-ocr-approved.json"),
        "js": str(js_path),
        "csv": str(csv_path),
        "records": len(unique),
        "duplicates_skipped": duplicate_ids,
    }


def _write_csv(path: Path, groups: list[dict[str, Any]]) -> None:
    import csv

    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(["Date", "Order", "Item", "Reference", "Value", "Unit", "RecordID", "Confidence", "SourceFiles", "ReviewNote"])
        for group in sorted(groups, key=lambda item: (item.get("date") or "", item.get("department") or "", item.get("id") or "")):
            keys = sorted(group.get("items", {}).keys())
            for order, key in enumerate(keys, 1):
                field = FIELD_BY_KEY.get(key)
                meta = group.get("field_meta", {}).get(key, {})
                ref = meta.get("reference_range")
                reference = ""
                if isinstance(ref, dict):
                    reference = str(ref.get("text") or "")
                writer.writerow(
                    [
                        group.get("date") or "",
                        order,
                        field.en if field else key,
                        reference,
                        meta.get("value", ""),
                        meta.get("unit", ""),
                        group.get("id") or "",
                        meta.get("confidence", ""),
                        "|".join(meta.get("source_files", [])),
                        group.get("review_note") or "OCR นำร่อง (อนุมัติบนเครื่องแล้ว)",
                    ]
                )


def finalize_ready() -> dict[str, Any]:
    """Safety-net move for already approved groups (e.g. retry after a file lock)."""
    state = load_state()
    approved = load_approved()
    moved_all: list[str] = []
    skipped_all: list[str] = []
    missing_all: list[str] = []
    changed = False
    for group in approved:
        result = move_files_for_group(group, state)
        if result["moved"] or result["skipped"]:
            changed = True
        moved_all.extend(result["moved"])
        skipped_all.extend(result["skipped"])
        missing_all.extend(result["missing"])
    if changed:
        save_json(APPROVED, approved)
        save_json(STATE, state)
    return {"moved": moved_all, "skipped": skipped_all, "missing": missing_all}


def monitor_summary() -> dict[str, Any]:
    state = load_state()
    pending = load_pending()
    files = image_files()
    known = state.get("files", {})
    new_count = 0
    counts: dict[str, int] = {}
    for path in files:
        try:
            h = sha256_file(path)
        except OSError:
            continue
        entry = known.get(h)
        if not entry:
            new_count += 1
            continue
        status = str(entry.get("status") or "UNKNOWN")
        counts[status] = counts.get(status, 0) + 1
    return {
        "inbox_files": len(files),
        "new_files": new_count,
        "pending_groups": len(pending.get("groups", [])),
        "date_pending_groups": len([
            g for g in pending.get("groups", [])
            if g.get("auto_value_ready") and not (g.get("date") and not g.get("date_needs_review"))
        ]),
        "approved_groups": len(load_approved()),
        "non_core_groups": len(load_non_core()),
        "general_archived_files": sum(
            1 for entry in known.values()
            if entry.get("status") == "GENERAL_ARCHIVED"
        ),
        "unsupported_archived_files": sum(
            1 for entry in known.values()
            if entry.get("status") == "UNSUPPORTED_ARCHIVED"
        ),
        "valid_files": len([p for p in VALID.iterdir() if p.is_file()]) if VALID.exists() else 0,
        "status_counts": counts,
    }
