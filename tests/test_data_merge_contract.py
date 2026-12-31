# -*- coding: utf-8 -*-
"""Guard against Google Sheet sync replacing the full lab history again."""
from __future__ import annotations

import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
JS = (ROOT / "assets" / "js" / "CKD_Lab_Tracker.js").read_text(encoding="utf-8")
HTML = (ROOT / "CKD_Lab_Tracker.html").read_text(encoding="utf-8")


class DataMergeContractTest(unittest.TestCase):
    def test_sheet_sync_merges_instead_of_replacing_lab_history(self):
        self.assertNotRegex(JS, r"DB\.records\s*=\s*records\s*;")
        self.assertRegex(JS, r"DB\.records\s*=\s*mergeLabRecords\(DB\.records,records,true\)")

    def test_legacy_defaults_are_restored_without_overwriting_current_data(self):
        self.assertRegex(JS, r"function restoreLegacyDefaults\(db\)")
        self.assertRegex(JS, r"db\.records=mergeLabRecords\(db\.records,base\.records,false\)")
        self.assertRegex(JS, r"restoreLegacyDefaults\(DB\);")

    def test_merge_uses_hospital_date_and_department_as_identity(self):
        self.assertRegex(JS, r"function labRecordKey\(r\)")
        self.assertIn("String((r&&r.date)||'')", JS)
        self.assertIn("String((r&&r.dept)||'med')", JS)

    def test_page_loads_fresh_javascript_version(self):
        self.assertRegex(HTML, r"assets/js/CKD_Lab_Tracker\.js\?v=20261231-data-merge")


if __name__ == "__main__":
    unittest.main()
