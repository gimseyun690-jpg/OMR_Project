"""Run the real reader and correction dialog on a generated, fixed-grid sheet."""

from pathlib import Path
from tempfile import TemporaryDirectory

import cv2
import numpy as np

from logic.omr_engine import OMREngine


def make_sheet():
    # Choices printed on the form start at 1. The engine returns zero-based indexes.
    answers = [(2,), (1,), (4,), (), (3,), (5,), (1, 4), (3,), (2,), (5,)]
    image = np.full((828, 676, 3), 255, dtype=np.uint8)
    ink, form = (75, 55, 28), (136, 120, 232)
    cv2.putText(image, "OMR    /    SAMPLE", (36, 65),
                cv2.FONT_HERSHEY_DUPLEX, 1.24, ink, 2, cv2.LINE_AA)
    cv2.line(image, (36, 94), (640, 94), ink, 3)
    centers = [176 + 104 * i for i in range(5)]
    for i, x in enumerate(centers, 1):
        cv2.putText(image, str(i), (x - 11, 147), cv2.FONT_HERSHEY_DUPLEX,
                    1.07, ink, 2, cv2.LINE_AA)
    regions = []
    for number, filled in enumerate(answers, 1):
        y = 196 + (number - 1) * 62
        cv2.line(image, (36, y + 31), (640, y + 31), (238, 231, 245), 2)
        cv2.putText(image, f"{number:02}", (48, y + 11),
                    cv2.FONT_HERSHEY_DUPLEX, 0.95, ink, 2, cv2.LINE_AA)
        row = []
        for choice, x in enumerate(centers, 1):
            cv2.circle(image, (x, y), 17, form, 2, cv2.LINE_AA)
            if choice in filled:
                cv2.circle(image, (x, y), 14, (34, 34, 34), -1, cv2.LINE_AA)
            row.append((x - 17, y - 17, 34, 34))
        regions.append(row)
    return image, regions


def main():
    from PySide2.QtWidgets import QApplication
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
        dialog.lbl_info.setText("  합성 답안지     /     10문항     /     5지선다")
        dialog.setWindowTitle("합성 답안지 검토 연습")
        dialog.set_navigation_enabled(False, False)
        dialog.btn_save.setText("검토 마치기")
        dialog.lbl_save_hint.setText("연습용입니다. 변경 사항은 저장되지 않습니다.")
        dialog.resize(1400, 812)
        dialog.exec_()


if __name__ == "__main__":
    main()
