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
    
    COLUMN_SEPARATOR = 40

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
        columns = self._split_into_columns(preprocessed, expected_columns=num_items)

        custom_config = (
            r"--oem 3 --psm 6 -l eng "
            r"-c preserve_interword_spaces=1 "
            r"-c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz& "
        )

        # Stack the columns into a single image so OCR runs in one tesseract
        # invocation instead of one per column. Each tesseract call pays a fixed
        # ~1s process-startup + model-load cost regardless of image size, so a
        # per-column loop multiplied that overhead by the number of columns.
        # Columns stay isolated as separate vertical bands, which preserves the
        # per-column accuracy (e.g. names that wrap across two rows).
        canvas, bands = self._stack_columns(columns)
        data = pytesseract.image_to_data(
            canvas, config=custom_config, output_type=pytesseract.Output.DICT
        )
        column_texts = self._group_words_by_column(data, bands)

        items = []
        for merged in column_texts:
            if not merged:
                continue
            split_text = re.sub(r'([a-z])([A-Z])', r'\1 \2', merged)
            items.append(self._correct_ocr_terms(split_text))

        return items

    def _stack_columns(self, columns):
        """
        Stack column images vertically into a single canvas, padded to a common
        width and separated by blank rows. Returns the canvas and the
        (y_start, y_end) band for each column so recognized words can be mapped
        back to the column they came from.
        """
        max_w = max(col.shape[1] for col in columns)
        separator = np.zeros((self.COLUMN_SEPARATOR, max_w), dtype=np.uint8)

        parts = []
        bands = []
        y = 0
        for i, col in enumerate(columns):
            h, w = col.shape[:2]
            if w < max_w:
                col = cv2.copyMakeBorder(
                    col, 0, 0, 0, max_w - w, cv2.BORDER_CONSTANT, value=0
                )
            parts.append(col)
            bands.append((y, y + h))
            y += h
            if i != len(columns) - 1:
                parts.append(separator)
                y += self.COLUMN_SEPARATOR

        return np.vstack(parts), bands

    def _group_words_by_column(self, data, bands):
        """
        Reconstruct per-column text from image_to_data output by bucketing each
        recognized word into the column band its vertical center falls in.
        Returns one merged string per column (empty string if nothing matched).
        """
        column_lines = [dict() for _ in bands]
        for i, word in enumerate(data["text"]):
            word = word.strip()
            if not word:
                continue

            center_y = data["top"][i] + data["height"][i] / 2
            column_index = next(
                (idx for idx, (start, end) in enumerate(bands) if start <= center_y < end),
                None,
            )
            if column_index is None:
                continue

            line_key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
            column_lines[column_index].setdefault(line_key, []).append(
                (data["left"][i], word)
            )

        texts = []
        for lines in column_lines:
            words = []
            for line_key in sorted(lines):
                words.extend(word for _, word in sorted(lines[line_key]))
            texts.append(" ".join(words))

        return texts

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

        peak = projection.max()
        if peak == 0:
            # No reward text detected (e.g. not on the relic reward screen).
            return 1

        projection = projection / peak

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
    