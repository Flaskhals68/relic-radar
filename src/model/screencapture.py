import pygetwindow
import pyautogui
from PIL import Image
from pathlib import Path
from screeninfo import get_monitors

PADDING_LEFT_RATIO = 1/4
PADDING_RIGHT_RATIO = 1/4
PADDING_TOP_RATIO = 1/2.62
PADDING_BOTTOM_RATIO = 1/1.75

def screenshot(path: Path) -> Path:
    tmp_dir = Path("tmp_data")
    tmp_dir.mkdir(parents=True, exist_ok=True)
    window = _get_warframe_window()
    pyautogui.screenshot(str(path))
    img = Image.open(path)
    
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
    
    # if is_windowed:
    #     img_cropped = self._crop_image_windowed(img)
    # else:
    # img_cropped = _crop_image_fullscreen(img)
    img_cropped = _crop_image(img)
        
    img_cropped.save(path)
    return path
    
def _get_warframe_window():
    titles = pygetwindow.getAllTitles()
    if "Warframe" not in titles:
        raise Exception("No running Warframe instance found")
    return pygetwindow.getWindowsWithTitle("Warframe")[0]
    
def _crop_image(img):
        w = img.width
        h = img.height
        pl, pt, pr, pb = _calculate_paddings(w, h)
        img=img.crop((pl, pt, w-pr, h-pb))
        return img
    
def _calculate_paddings(w, h):
        pl = w * PADDING_LEFT_RATIO
        pr = w * PADDING_RIGHT_RATIO
        pt = h * PADDING_TOP_RATIO
        pb = h * PADDING_BOTTOM_RATIO
        return pl, pt, pr, pb
    
def _crop_image_fullscreen(img):
    w, h = img.size
    pl, pt, pr, pb = _calculate_paddings(w, h)
    return img.crop((pl, pt, w - pr, h - pb))

def _crop_image_windowed(img):
    """
    Special cropping for windowed mode - accounts for window borders
    """
    w, h = img.size
    pl, pt, pr, pb = _calculate_paddings(w, h)
    pt += h * 0.015
    pb -= h * 0.01
    
    return img.crop((pl, pt, w - pr, h - pb))

def _is_windowed_mode(window):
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
        tolerance = 10
        is_fullscreen = (abs(window.width - screen_width) <= tolerance and 
                         abs(window.height - screen_height) <= tolerance)
        
        return not is_fullscreen