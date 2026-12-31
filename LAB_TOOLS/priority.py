# -*- coding: utf-8 -*-
"""Trend priority by clinical relevance for this CKD / diabetes / eye tracker.

Priority follows the app's existing KEY_LAB_ORDER plus the key HbA1c and eye
fields. Only core fields can block a trend record. Supporting and secondary
fields are kept when they pass, but their conflicts do not keep a core trend
visit pending.
"""
from __future__ import annotations

CORE_TREND_KEYS = frozenset({
    "k", "na", "egfr", "cr", "bun", "acr", "p", "a1c",
    "iop_od", "iop_os", "cdr_od", "cdr_os",
})
SUPPORTING_KEYS = frozenset({"alb", "ca", "hco3", "hb"})
SECONDARY_KEYS = frozenset({
    "uric", "fbs", "chol", "tg", "hdl", "ldl", "upro", "uph", "usg",
    "rnfl_od", "rnfl_os", "vf_od", "vf_os", "va_od", "va_os", "dr",
})


def priority_for(key: str) -> str:
    if key in CORE_TREND_KEYS:
        return "P0_CORE"
    if key in SUPPORTING_KEYS:
        return "P1_SUPPORT"
    return "P2_SECONDARY"


def core_keys(field_meta: dict) -> list[str]:
    return sorted(key for key in field_meta if key in CORE_TREND_KEYS)


def core_fields_accepted(field_meta: dict) -> bool:
    keys = core_keys(field_meta)
    return bool(keys) and all(field_meta[key].get("accepted") for key in keys)


def core_fields_unresolved(field_meta: dict) -> list[str]:
    return sorted(
        key for key in core_keys(field_meta)
        if not field_meta[key].get("accepted")
    )

