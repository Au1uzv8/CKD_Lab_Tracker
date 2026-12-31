# -*- coding: utf-8 -*-
"""Versioned reference anchors for contextual OCR verdicts.

Reference intervals are used as scale/precision priors, NOT as a clinical
normal/abnormal gate. A genuinely abnormal result can still be an excellent OCR
reading. Hospital-specific ranges come from the Bhumibol Adulyadej Hospital app
screens used by this pilot and are corroborated by published hospital case
reports where available. External ranges are from MedlinePlus and Mayo Clinic
Laboratories. Values and reporting precision vary by laboratory and period.
"""
from __future__ import annotations

ANCHOR_VERSION = "bhumibol-context-v1"
PROFILE = "Bhumibol Adulyadej Hospital laboratory context"
RETRIEVED = "2026-12-31"

MP_CMP = "https://medlineplus.gov/ency/article/003468.htm"
MP_BMP = "https://medlineplus.gov/ency/article/003462.htm"
MP_A1C = "https://medlineplus.gov/ency/article/003640.htm"
MP_ACR = "https://medlineplus.gov/ency/article/003591.htm"
MP_GFR = "https://medlineplus.gov/ency/article/007305.htm"
MAYO_CR = "https://test.mayocliniclabs.com/test-catalog/overview/48216"
BH_POSTER = "https://apcrrt2025.com/media/abstract-presentation/poster/Poster-P-52%20(RA-P-004).pdf"
BH_POSTER_2 = "https://apcrrt2025.com/media/abstract-presentation/poster/Poster-P-05%20(EO-P-013).pdf"

# (low, high) where None means open-ended. low=None is a "< upper" range.
ANCHORS = {
    "k": {
        "unit": "mmol/L", "hospital_ref": (3.5, 5.1), "general_ref": (3.7, 5.2),
        "decimals": (1, 2), "typical_decimals": 1, "sources": [MP_CMP, MP_BMP, BH_POSTER],
    },
    "na": {
        "unit": "mmol/L", "hospital_ref": (135.0, 145.0), "general_ref": (135.0, 145.0),
        "decimals": (0,), "typical_decimals": 0, "sources": [MP_CMP, BH_POSTER],
    },
    "cr": {
        "unit": "mg/dL", "hospital_ref": (0.51, 0.95), "general_ref": (0.6, 1.3),
        "decimals": (2,), "typical_decimals": 2,
        "sources": [MP_CMP, MAYO_CR, BH_POSTER, BH_POSTER_2],
        # Mayo recommends whole numbers for the SI unit; this app uses mg/dL.
        "unit_decimals": {"mg/dL": (2,), "µmol/L": (0,), "umol/L": (0,)},
    },
    "egfr": {
        "unit": "mL/min", "hospital_ref": (60.0, None), "general_ref": (90.0, 120.0),
        "decimals": (0, 2), "typical_decimals": 2, "sources": [MP_GFR, MAYO_CR],
        "note": "Mayo recommends whole-number reporting; the hospital app and source lab report 2 decimals.",
    },
    "a1c": {
        "unit": "%", "hospital_ref": (None, 5.7), "general_ref": (None, 5.7),
        "decimals": (1,), "typical_decimals": 1, "sources": [MP_A1C],
    },
    "acr": {
        "unit": "mgA/gC", "hospital_ref": (0.0, 20.0), "general_ref": (0.0, 30.0),
        "decimals": (0,), "typical_decimals": 0, "sources": [MP_ACR],
        "note": "The hospital app prints 0-20; MedlinePlus uses <30 mg/g as a general healthy reference.",
    },
    "alb": {
        "unit": "g/dL", "hospital_ref": (3.5, 5.5), "general_ref": (3.4, 5.4),
        "decimals": (1,), "typical_decimals": 1, "sources": [MP_CMP],
    },
    "bun": {
        "unit": "mg/dL", "hospital_ref": (6.0, 20.0), "general_ref": (6.0, 20.0),
        "decimals": (0,), "typical_decimals": 0, "sources": [MP_CMP, MP_BMP],
    },
    "ca": {
        "unit": "mg/dL", "hospital_ref": (8.4, 10.2), "general_ref": (8.5, 10.2),
        "decimals": (1, 2), "typical_decimals": 1, "sources": [MP_CMP, MP_BMP],
    },
    "hco3": {
        "unit": "mmol/L", "hospital_ref": (22.0, 29.0), "general_ref": (23.0, 29.0),
        "decimals": (0,), "typical_decimals": 0, "sources": [MP_CMP, MP_BMP],
    },
    "p": {
        "unit": "mg/dL", "hospital_ref": (2.5, 4.5), "general_ref": (2.5, 4.5),
        "decimals": (1, 2), "typical_decimals": 1, "sources": [MP_CMP],
    },
    "uric": {
        "unit": "mg/dL", "hospital_ref": (3.0, 7.0), "general_ref": (2.4, 7.0),
        "decimals": (1,), "typical_decimals": 1, "sources": [MP_CMP],
        "note": "Sex-specific external ranges vary; the hospital printed 3-7 in the captured context.",
    },
    "chol": {
        "unit": "mg/dL", "hospital_ref": (130.0, 200.0), "general_ref": (None, 200.0),
        "decimals": (0,), "typical_decimals": 0, "sources": [MP_CMP],
        "note": "The hospital printed range is 130-200; MedlinePlus uses a desirable <200 frame.",
    },
    "ldl": {
        "unit": "mg/dL", "hospital_ref": (0.0, 130.0), "general_ref": (None, 100.0),
        "decimals": (0,), "typical_decimals": 0, "sources": [MP_CMP],
    },
    "tg": {
        "unit": "mg/dL", "hospital_ref": (50.0, 200.0), "general_ref": (None, 150.0),
        "decimals": (0,), "typical_decimals": 0, "sources": [MP_CMP],
    },
    "hdl": {
        "unit": "mg/dL", "hospital_ref": (None, None), "general_ref": (40.0, None),
        "decimals": (0,), "typical_decimals": 0, "sources": [MP_CMP],
        "note": "Hospital reference was not parsed from the captured screens; no hospital range is assumed.",
    },
    "fbs": {
        "unit": "mg/dL", "hospital_ref": (None, None), "general_ref": (70.0, 100.0),
        "decimals": (0,), "typical_decimals": 0, "sources": [MP_BMP],
    },
    "usg": {
        "unit": "", "hospital_ref": (1.003, 1.03), "general_ref": (1.003, 1.030),
        "decimals": (3,), "typical_decimals": 3, "sources": [],
        "note": "Reference range and three-decimal reporting are directly visible on the hospital urinalysis screens.",
    },
    "upro": {
        "unit": "+", "hospital_ref": (0.0, 0.0), "general_ref": (0.0, 0.0),
        "decimals": (0,), "typical_decimals": 0, "sources": [],
        "note": "Qualitative Negative/1+/2+/3+ is mapped to the baseline's numeric 0-4 field.",
    },
    "uph": {
        "unit": "", "hospital_ref": (5.0, 8.0), "general_ref": (5.0, 8.0),
        "decimals": (1,), "typical_decimals": 1, "sources": [],
        "note": "Range seen on the urinalysis screen; the pilot parser does not reliably read this row yet.",
    },
}

# The remaining eye fields are kept for the shared schema. Their precision comes
# from the app baseline; external eye ranges are not needed for this lab batch.
