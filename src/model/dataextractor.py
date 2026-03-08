import pygetwindow
import pyautogui
import cv2
import re
import pytesseract
from PIL import Image
import numpy as np
import difflib
from screeninfo import get_monitors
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
        self.tmp_dir = Path("tmp_data")
        self.tmp_dir.mkdir(parents=True, exist_ok=True)
        self.img_path = self.tmp_dir / "screenshot.png"
        
    def get_items_on_screen(self) -> list[str]:
        _ = self._screenshot()
        items = self._extract_item_names(str(self.img_path))
        print(items)
        return items
        
    def _screenshot(self):
        titles = pygetwindow.getAllTitles()
        
        if "Warframe" not in titles:
            raise Exception("No running Warframe instance found")
        
        window = pygetwindow.getWindowsWithTitle("Warframe")[0]
        is_windowed = self._is_windowed_mode(window)
        print(f"IS WINDOWED: {is_windowed}")
        pyautogui.screenshot(str(self.img_path))
        img = Image.open(self.img_path)
        
        # Crop to Warframe window
        left, top = window.topleft
        right, bottom = window.bottomright
        img = img.crop((left, top, right, bottom))
        
        # # Scale img to 16:9 ratio
        # target_ratio = 16 / 9
        # current_ratio = img.width / img.height
        
        # if current_ratio > target_ratio:
        #     # Too wide, crop width
        #     new_width = int(img.height * target_ratio)
        #     left = (img.width - new_width) // 2
        #     img = img.crop((left, 0, left + new_width, img.height))
        # else:
        #     # Too tall, crop height
        #     new_height = int(img.width / target_ratio)
        #     top = (img.height - new_height) // 2
        #     img = img.crop((0, top, img.width, top + new_height))
        
        if is_windowed:
            img_cropped = self._crop_image_windowed(img)
        else:
            img_cropped = self._crop_image_fullscreen(img)
        img_cropped = self._crop_image(img)
            
        # img_cropped.show()
        img_cropped.save(self.img_path)
        return img_cropped
        
    def _test(self):
        # img = Image.open("./tmp_data/test_cropped.png")
        # img = Image.open("./tmp_data/test_1440p.png")
        # img_cropped = self._crop_image(img)
        # img_cropped.show()
        # img_cropped.save("./tmp_data/test_cropped.png")
        # items = self._extract_item_names("./tmp_data/test_cropped.png")
        items = self._extract_item_names("./tmp_data/screenshot.png")
        print(items)
        return items
    
    def _crop_image(self, img):
        w = img.width
        h = img.height
        pl, pt, pr, pb = self._calculate_paddings(w, h)
        img=img.crop((pl, pt, w-pr, h-pb))
        return img

        
    # Calculate crop paddings so only item names are in image
    def _calculate_paddings(self, w, h):
        pl = w * self.PADDING_LEFT_RATIO
        pr = w * self.PADDING_RIGHT_RATIO
        pt = h * self.PADDING_TOP_RATIO
        pb = h * self.PADDING_BOTTOM_RATIO
        # pl = 0
        # pr = 0
        # pt = 0
        # pb = h - (h*0.025)
        return pl, pt, pr, pb
   
    def _extract_item_names(self, img_path: str):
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
                # Split words on uppercase letters
                split_text = re.sub(r'([a-z])([A-Z])', r'\1 \2', merged)
                items.append(self._correct_ocr_terms(split_text))

        return items

    def _preprocess_img(self, img):
        # Isolate yellow/gold text in HSV
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        lower_gold = np.array([15, 40, 80], dtype=np.uint8)
        upper_gold = np.array([40, 255, 255], dtype=np.uint8)
        mask = cv2.inRange(hsv, lower_gold, upper_gold)

        # Clean up noise + connect letter parts
        kernel = np.ones((2, 2), np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=1)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=1)

        # Upscale for better OCR
        mask = cv2.resize(mask, None, fx=2.0, fy=2.0, interpolation=cv2.INTER_CUBIC)
        return mask

    def _split_into_columns(self, img, expected_columns=4):
        _, w = img.shape[:2]
        col_w = w // expected_columns
        columns = []

        for i in range(expected_columns):
            x1 = i * col_w
            x2 = w if i == expected_columns - 1 else (i + 1) * col_w

            # small inner margin to avoid border lines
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
        # Split into words/punctuation while preserving separators
        parts = re.findall(r"[A-Za-z]+|[^A-Za-z]+", text)
        corrected = []

        for part in parts:
            if not part.isalpha():
                corrected.append(part)
                continue

            if len(part) < 3 or part[0].islower():
                continue

            # Keep short words untouched (Prime, Forma, etc. are usually fine)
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
    
    def _is_windowed_mode(self, window):
        """
        Detect if a window is in windowed mode by comparing to screen resolution
        """
        # Get the monitor where the window is located
        window_center_x = window.left + window.width // 2
        window_center_y = window.top + window.height // 2
        
        for monitor in get_monitors():
            if (monitor.x <= window_center_x <= monitor.x + monitor.width and
                monitor.y <= window_center_y <= monitor.y + monitor.height):
                screen_width = monitor.width
                screen_height = monitor.height
                break
        else:
            # Fallback to primary monitor
            screen_width, screen_height = pyautogui.size()
        
        # Check if window size matches screen size
        # Add a small tolerance (e.g., taskbar might reduce height slightly)
        tolerance = 10  # pixels
        is_fullscreen = (abs(window.width - screen_width) <= tolerance and 
                         abs(window.height - screen_height) <= tolerance)
        
        return not is_fullscreen
    
    def _crop_image_windowed(self, img):
        """
        Special cropping for windowed mode - accounts for window borders
        """
        w, h = img.size
        pl, pt, pr, pb = self._calculate_paddings(w, h)
        pt += h * 0.015
        pb -= h * 0.01
        
        return img.crop((pl, pt, w - pr, h - pb))
    
    def _crop_image_fullscreen(self, img):
        """
        Original cropping for fullscreen mode
        """
        w, h = img.size
        pl, pt, pr, pb = self._calculate_paddings(w, h)
        return img.crop((pl, pt, w - pr, h - pb))