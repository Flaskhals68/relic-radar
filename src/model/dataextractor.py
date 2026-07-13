import cv2
import re
import pytesseract
import numpy as np
from pathlib import Path

class DataExtractor:
    COLUMN_SEPARATOR = 40

    # Ink-density thresholds used to locate the reward text. Both are fractions
    # of the strongest column/row in the mask, so they are resolution agnostic.
    COLUMN_INK_THRESHOLD = 0.08
    ROW_INK_THRESHOLD = 0.15

    # A reward column must cover at least this fraction of the strip; anything
    # narrower is UI speckle rather than a name.
    MIN_COLUMN_WIDTH_RATIO = 0.10

    MAX_REWARDS = 4

    # Slack kept around a cropped name so glyph edges are not shaved off, and
    # the quiet margin tesseract expects around a block of text.
    PADDING = 10
    BORDER = 25

    # Words recognized below this confidence are icon/UI noise bleeding into the
    # gold mask rather than real characters.
    MIN_CONFIDENCE = 30

    # Used for bulk items, e.g. "2 X Forma Blueprint"
    COUNT_PREFIX = re.compile(r"^\s*\d+\s*[xX]\s+")

    def __init__(self):
        pass

    def extract_item_names(self, img_path: Path) -> list[str]:
        """
        Extract item names from screenshot using OCR
        """
        img = cv2.imread(str(img_path))
        if img is None:
            raise FileNotFoundError(f"Image not found or could not be loaded: {img_path}")

        mask = self._preprocess_img(img)
        regions = self._find_text_regions(mask)
        if not regions:
            return []

        columns = [self._crop_column(mask, start, end) for start, end in regions]

        
        canvas, bands = self._stack_columns(columns)

        custom_config = r"--oem 3 --psm 6 -l eng -c preserve_interword_spaces=1"
        data = pytesseract.image_to_data(
            canvas, config=custom_config, output_type=pytesseract.Output.DICT
        )
        column_texts = self._group_words_by_column(data, bands)

        return [
            self.COUNT_PREFIX.sub("", text) for text in column_texts if text
        ]

    def _find_text_regions(self, mask) -> list[tuple[int, int]]:
        """
        Locate each reward name by its horizontal ink density. The reward
        columns are not evenly spaced across the strip, so they have to be cut
        on the actual gaps between names -- slicing the strip into equal parts
        cuts through the text itself.
        """
        _, w = mask.shape

        projection = np.sum(mask > 0, axis=0)
        kernel = np.ones(25) / 25
        projection = np.convolve(projection, kernel, mode="same")

        peak = projection.max()
        if peak == 0:
            # No reward text detected (e.g. not on the relic reward screen).
            return []

        projection = projection / peak

        regions = self._runs_above(projection >= self.COLUMN_INK_THRESHOLD)

        min_width = w * self.MIN_COLUMN_WIDTH_RATIO
        regions = [r for r in regions if (r[1] - r[0]) > min_width]

        if len(regions) > self.MAX_REWARDS:
            widest = sorted(regions, key=lambda r: r[1] - r[0], reverse=True)
            regions = sorted(widest[: self.MAX_REWARDS])

        return regions

    def _crop_column(self, mask, start: int, end: int):
        """
        Cut a single reward name out of the mask, trimming the rows above and
        below the text (relic icons and UI edges bleed into the gold mask and
        OCR happily turns them into stray characters).
        """
        h, w = mask.shape
        column = mask[:, max(0, start - self.PADDING): min(w, end + self.PADDING)]

        rows = np.sum(column > 0, axis=1)
        peak = rows.max()
        if peak:
            text_rows = self._runs_above(rows >= peak * self.ROW_INK_THRESHOLD)
            if text_rows:
                # Span the first to the last text row so names that wrap onto a
                # second line keep both lines.
                top = max(0, text_rows[0][0] - self.PADDING)
                bottom = min(h, text_rows[-1][1] + self.PADDING)
                column = column[top:bottom]

        return cv2.copyMakeBorder(
            column,
            self.BORDER,
            self.BORDER,
            self.BORDER,
            self.BORDER,
            cv2.BORDER_CONSTANT,
            value=0,
        )

    @staticmethod
    def _runs_above(flags) -> list[tuple[int, int]]:
        """Contiguous (start, end) runs of True in a boolean 1-D array."""
        runs = []
        start = None
        for i, on in enumerate(flags):
            if on and start is None:
                start = i
            elif not on and start is not None:
                runs.append((start, i))
                start = None
        if start is not None:
            runs.append((start, len(flags)))
        return runs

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

            if float(data["conf"][i]) < self.MIN_CONFIDENCE:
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
