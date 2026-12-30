import os
import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide2.QtWidgets import QApplication, QCheckBox

from database import DBManager
from logic.omr_engine import OMREngine
from logic.services.db_repository import DBRepository
from logic.services.scan_service import ScanService
from tools.review_demo import make_sheet
from ui.scanner.popups.error_editor_score import ScoreErrorCorrectionDialog


class ReviewFlowTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.image, regions = make_sheet()
        self.status, self.rows, _ = OMREngine().analyze_sheet_cv(self.image, regions)

    def test_unmarked_print_does_not_trigger_choices(self):
        paper, regions = make_sheet(blank=True)
        self.assertEqual([len(row) for row in regions], [5] * 10)
        _, rows, _ = OMREngine().analyze_sheet_cv(paper, regions)
        self.assertEqual([row["marked"] for row in rows], [[] for _ in range(10)])
        # The fourth row really contains a light stroke even though it reads as blank.
        x, y, w, h = regions[3][1]
        marked = self.image[y:y + h, x:x + w]
        plain = paper[y:y + h, x:x + w]
        self.assertLess(marked.mean(), plain.mean() - 5)

    def test_fixed_grid(self):
        self.assertEqual(self.status, "오류")
        self.assertEqual([row["marked"] for row in self.rows],
                         [[1], [0], [3], [], [2], [4], [0, 3], [2], [1], [4]])
        self.assertEqual([(r["q_num"], r["status"]) for r in self.rows
                          if r["status"] != "정상"], [(4, "공란"), (7, "중복")])

    def test_checkboxes_refresh_visible_review_status(self):
        dialog = ScoreErrorCorrectionDialog(image_cv=self.image, scan_results=self.rows)
        self.addCleanup(dialog.close)
        table = dialog.table_left
        self.assertIn("[4번 문항] 공백", dialog.lbl_log.text())
        table.cellWidget(3, 2).findChild(QCheckBox).click()
        self.assertNotIn("[4번 문항]", dialog.lbl_log.text())
        self.assertIn("[7번 문항] 중복", dialog.lbl_log.text())
        table.cellWidget(6, 4).findChild(QCheckBox).click()
        self.assertEqual(dialog.lbl_log.text(), "모든 문항이 정상입니다.")
        self.assertEqual(table.item(6, 0).toolTip(), "정상")
        table.cellWidget(6, 4).findChild(QCheckBox).click()
        self.assertIn("[7번 문항] 중복", dialog.lbl_log.text())

    def test_correction_history_and_review_state(self):
        with TemporaryDirectory() as tmp:
            path = str(Path(tmp, "test.db"))
            db = DBManager(str(Path(tmp, "master.db")))
            db.create_project_tables(path)
            service = ScanService(DBRepository(db))
            db.insert_scan_result(path, {
                "read_num": 1, "path": "sample.png",
                "mark_result": "214035X325", "is_valid": 0,
            })
            original = db.get_scan_by_read_num(path, 1)
            self.rows[3].update(marked=[1], status="정상")
            self.rows[6].update(marked=[0], status="정상")
            service.save_corrected_data(path, original, self.rows)
            with closing(sqlite3.connect(path)) as conn:
                edit = conn.execute("SELECT before_result, after_result FROM manual_edits").fetchall()
                result = conn.execute("SELECT mark_result, is_valid, review_done FROM tblScanData").fetchall()
            self.assertEqual(edit, [("214035X325", "2142351325")])
            self.assertEqual(result, [("2142351325", 1, 1)])
