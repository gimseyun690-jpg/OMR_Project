"""Exercise the correction dialog with a reproducible printed-form test case."""

from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import numpy as np

from logic.omr_engine import OMREngine


def _digit(sheet, value, center, color, size, weight):
    font = cv2.FONT_HERSHEY_DUPLEX
    (w, h), _ = cv2.getTextSize(str(value), font, size, weight)
    x, y = center
    cv2.putText(sheet, str(value), (x - w // 2, y + h // 2), font,
                size, color, weight, cv2.LINE_AA)


def _pencil(sheet, x, y, opacity, rng):
    """Simulate the overlapping strokes of a filled bubble, including light marks."""
    area = sheet[y - 23:y + 24, x - 23:x + 24]
    strokes = np.zeros(area.shape[:2], np.uint8)
    dx, dy = rng.integers(-2, 3, size=2)
    for offset in range(-11, 13, 3):
        length = int(np.sqrt(13 ** 2 - offset ** 2))
        sx = int(23 + dx + offset)
        top = int(23 + dy - length + rng.integers(-2, 3))
        bottom = int(23 + dy + length + rng.integers(-1, 4))
        cv2.line(strokes, (sx + 3, top), (sx - 3, bottom),
                 int(rng.integers(200, 256)), 5, cv2.LINE_AA)
    alpha = (strokes.astype(np.float32) * (opacity / 255.0))[:, :, None]
    area[:] = area * (1.0 - alpha) + np.array([34, 30, 27]) * alpha


def make_sheet(*, blank=False):
    """Build a new 10-row test grid in memory. No scan or database is read."""
    # Printed options are numbered from 1. The reader returns zero-based indices.
    choices = [(2,), (1,), (4,), (), (3,), (5,), (1, 4), (3,), (2,), (5,)]
    sheet = np.full((602, 460, 3), (232, 250, 253), np.uint8)
    rng = np.random.default_rng(377)
    ink, coral, teal = (52, 51, 42), (101, 101, 227), (164, 180, 79)
    cv2.rectangle(sheet, (45, 1), (111, 600), (222, 246, 192), -1)
    cv2.rectangle(sheet, (45, 1), (447, 600), teal, 2, cv2.LINE_AA)
    cv2.line(sheet, (111, 1), (111, 600), (204, 219, 139), 1)
    for x in range(46, 445, 9):
        cv2.line(sheet, (x, 301), (x + 4, 301), teal, 1, cv2.LINE_AA)
    regions = []
    for number, filled in enumerate(choices, 1):
        y = 31 + 60 * (number - 1)
        cv2.rectangle(sheet, (11, y - 6), (32, y + 6), ink, -1)
        _digit(sheet, number, (78, y), ink, 0.91, 2)
        row = []
        for choice in range(1, 6):
            x = 151 + (choice - 1) * 65
            cv2.circle(sheet, (x, y), 17, (100, 100, 221), 1, cv2.LINE_AA)
            _digit(sheet, choice, (x, y), coral, 0.78, 1)
            if not blank and choice in filled:
                _pencil(sheet, x, y, float(rng.uniform(0.68, 0.91)), rng)
            if not blank and (number, choice) == (4, 2):
                # This deliberately faint mark should be missed by the red cutoff.
                _pencil(sheet, x, y, 0.215, rng)
            row.append((x - 17, y - 17, 34, 34))
        regions.append(row)
    # Small variations in paper brightness exercise the reader's noise filter.
    paper = np.random.default_rng(122).normal(0, 2, (*sheet.shape[:2], 1))
    sheet = cv2.GaussianBlur(sheet, (5, 5), 0.94)
    return np.clip(sheet + paper, 0, 255).astype(np.uint8), regions


def main():
    from PySide2.QtWidgets import QApplication, QHeaderView
    from ui.scanner.popups.error_editor_score import ScoreErrorCorrectionDialog

    image, regions = make_sheet()
    _, rows, _ = OMREngine().analyze_sheet_cv(image, regions)
    app = QApplication([])
    app.setStyle("Fusion")
    with TemporaryDirectory() as tmp:
        path = Path(tmp, "sample.png")
        path.write_bytes(cv2.imencode(".png", image)[1].tobytes())
        dialog = ScoreErrorCorrectionDialog(
            image_cv=image, image_path=str(path), scan_results=rows
        )
        dialog.lbl_info.setText("  OMR 검수 연습     /     10문항     /     5지선다")
        dialog.setWindowTitle("OMR 답안지 검토 연습")
        dialog.set_navigation_enabled(False, False)
        dialog.btn_save.setText("검토 마치기")
        dialog.lbl_save_hint.setText("연습용입니다. 변경 사항은 저장되지 않습니다.")
        dialog.table_left.verticalHeader().setSectionResizeMode(QHeaderView.Stretch)
        dialog.table_left.clearSelection()
        # Keep the answer rows aligned with the corresponding printed bubbles.
        dialog.layout().addWidget(dialog.lbl_log)
        dialog.lbl_log.setFixedHeight(76)
        dialog.table_left.horizontalHeader().setFixedHeight(dialog.lbl_info.height())
        dialog.resize(1380, 806)
        dialog.exec_()


if __name__ == "__main__":
    main()
