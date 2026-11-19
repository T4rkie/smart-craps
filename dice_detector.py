import cv2
import numpy as np


class DiceDetector:
    def __init__(self, min_die_area=1800, max_die_area=80000):
        self.min_die_area = min_die_area
        self.max_die_area = max_die_area

    def detect(self, frame):
        annotated = frame.copy()
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (5, 5), 0)

        _, mask = cv2.threshold(
            gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU
        )
        mask = cv2.morphologyEx(
            mask,
            cv2.MORPH_CLOSE,
            np.ones((3, 3), np.uint8),
            iterations=2,
        )

        contours, _ = cv2.findContours(
            mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )

        candidates = []

        for contour in contours:
            area = cv2.contourArea(contour)
            if not self.min_die_area <= area <= self.max_die_area:
                continue

            x, y, w, h = cv2.boundingRect(contour)
            if w == 0 or h == 0:
                continue

            aspect = w / float(h)
            fill = area / float(w * h)
            if not 0.65 <= aspect <= 1.45 or fill < 0.55:
                continue

            roi = frame[y : y + h, x : x + w]
            pip_count, centers = self._count_pips(roi)

            if 1 <= pip_count <= 6:
                square_score = 1.0 - min(abs(1.0 - aspect), 1.0)
                score = area * square_score
                candidates.append(
                    (score, x, y, w, h, pip_count, centers)
                )

        candidates.sort(key=lambda item: item[0], reverse=True)
        candidates = candidates[:2]
        candidates.sort(key=lambda item: item[1])

        values = []

        for _, x, y, w, h, pips, centers in candidates:
            values.append(pips)
            cv2.rectangle(
                annotated, (x, y), (x + w, y + h), (0, 220, 0), 3
            )
            cv2.putText(
                annotated,
                str(pips),
                (x, max(30, y - 8)),
                cv2.FONT_HERSHEY_SIMPLEX,
                1.0,
                (0, 220, 0),
                2,
                cv2.LINE_AA,
            )

            for cx, cy in centers:
                cv2.circle(
                    annotated, (x + cx, y + cy), 6, (0, 0, 255), 2
                )

        return values, annotated, mask

    def _count_pips(self, roi):
        if roi.size == 0:
            return 0, []

        h, w = roi.shape[:2]
        margin_x = max(4, int(w * 0.10))
        margin_y = max(4, int(h * 0.10))
        inner = roi[
            margin_y : max(margin_y + 1, h - margin_y),
            margin_x : max(margin_x + 1, w - margin_x),
        ]

        if inner.size == 0:
            return 0, []

        gray = cv2.cvtColor(inner, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (5, 5), 0)
        binary = cv2.adaptiveThreshold(
            gray,
            255,
            cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
            cv2.THRESH_BINARY_INV,
            31,
            7,
        )
        binary = cv2.morphologyEx(
            binary,
            cv2.MORPH_OPEN,
            np.ones((3, 3), np.uint8),
            iterations=1,
        )

        contours, _ = cv2.findContours(
            binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )

        roi_area = inner.shape[0] * inner.shape[1]
        min_pip_area = max(12, roi_area * 0.002)
        max_pip_area = roi_area * 0.08
        centers = []

        for contour in contours:
            area = cv2.contourArea(contour)
            if not min_pip_area <= area <= max_pip_area:
                continue

            perimeter = cv2.arcLength(contour, True)
            if perimeter <= 0:
                continue

            circularity = 4 * np.pi * area / (perimeter * perimeter)
            _, _, cw, ch = cv2.boundingRect(contour)
            if ch == 0:
                continue

            aspect = cw / float(ch)
            if circularity < 0.45 or not 0.55 <= aspect <= 1.45:
                continue

            moment = cv2.moments(contour)
            if moment["m00"] == 0:
                continue

            cx = int(moment["m10"] / moment["m00"]) + margin_x
            cy = int(moment["m01"] / moment["m00"]) + margin_y
            centers.append((cx, cy))

        return len(centers), centers
