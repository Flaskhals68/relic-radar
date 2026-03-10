import cv2
import re
import pytesseract
import numpy as np
import difflib
from pathlib import Path

class DataExtractor:
    PADDING_LEFT_RATIO = 1/4
    PADDING_RIGHT_RATIO = 1/4
    PADDING_TOP_RATIO = 1/2.62
    PADDING_BOTTOM_RATIO = 1/1.75
    
    KNOWN_PART_TERMS = [
        "Blueprint",
        "Neuroptics",
        "Chassis",
        "Systems",
        "Barrel",
        "Receiver",
        "Stock",
        "Handle",
        "Blade",
        "Gauntlet",
        "Limb",
        "Forma",
        "Akbronco"
    ]
    
    def __init__(self):
        pass

    def extract_item_names(self, img_path: Path) -> list[str]:
        """
        Extract item names from screenshot using OCR
        """
        img = cv2.imread(img_path)
        if img is None:
            raise FileNotFoundError(f"Image not found or could not be loaded: {img_path}")

        preprocessed = self._preprocess_img(img)
        num_items = self._detect_item_count(preprocessed)
        print(num_items)
        columns = self._split_into_columns(preprocessed, expected_columns=num_items)

        custom_config = (
            r"--oem 3 --psm 6 -l eng "
            r"-c preserve_interword_spaces=1 "
            r"-c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz& "
        )

        items = []
        for col in columns:
            text = pytesseract.image_to_string(col, config=custom_config)
            lines = [re.sub(r"\s+", " ", ln).strip() for ln in text.splitlines() if ln.strip()]
            if lines:
                merged = " ".join(lines)
                split_text = re.sub(r'([a-z])([A-Z])', r'\1 \2', merged)
                items.append(self._correct_ocr_terms(split_text))

        return items

    def _preprocess_img(self, img):
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        lower_gold = np.array([15, 40, 80], dtype=np.uint8)
        upper_gold = np.array([40, 255, 255], dtype=np.uint8)
        mask = cv2.inRange(hsv, lower_gold, upper_gold)

        kernel = np.ones((2, 2), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=1)

        mask = cv2.resize(mask, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
        return mask

    def _split_into_columns(self, img, expected_columns=4):
        _, w = img.shape[:2]
        col_w = w // expected_columns
        columns = []

        for i in range(expected_columns):
            x1 = i * col_w
            x2 = w if i == expected_columns - 1 else (i + 1) * col_w

            margin = max(2, int(col_w * 0.03))
            x1 = min(w - 1, x1 + margin)
            x2 = max(x1 + 1, x2 - margin)

            columns.append(img[:, x1:x2])

        return columns
    
    def _detect_item_count(self, mask):
        _, w = mask.shape

        projection = np.sum(mask > 0, axis=0)

        kernel = np.ones(25) / 25
        projection = np.convolve(projection, kernel, mode="same")

        projection = projection / projection.max()

        gap_threshold = 0.08
        gaps = projection < gap_threshold

        regions = []
        start = None

        for i, val in enumerate(~gaps):
            if val and start is None:
                start = i
            elif not val and start is not None:
                regions.append((start, i))
                start = None

        if start is not None:
            regions.append((start, w))

        min_width = w * 0.10
        regions = [r for r in regions if (r[1] - r[0]) > min_width]

        count = len(regions)

        return max(1, min(4, count))
    
    def _correct_ocr_terms(self, text: str) -> str:
        parts = re.findall(r"[A-Za-z]+|[^A-Za-z]+", text)
        corrected = []

        for part in parts:
            if not part.isalpha():
                corrected.append(part)
                continue

            if len(part) < 3 or part[0].islower():
                continue

            if len(part) < 5:
                corrected.append(part)
                continue

            match = difflib.get_close_matches(
                part.lower(),
                [t.lower() for t in self.KNOWN_PART_TERMS],
                n=1,
                cutoff=0.75,
            )

            if match:
                canonical = next(t for t in self.KNOWN_PART_TERMS if t.lower() == match[0])
                corrected.append(canonical)
            else:
                corrected.append(part)

        return "".join(corrected).strip()
    