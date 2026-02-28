import pygetwindow
import pyautogui
from PIL import Image


class DataExtractor:
    PADDING_LEFT_RATIO = 1/4
    PADDING_RIGHT_RATIO = 1/4
    PADDING_TOP_RATIO = 1/2.55
    PADDING_BOTTOM_RATIO = 1/1.8
    
    def __init__(self):
        self.img_path = "./tmp_data/screenshot.png"
        self._test()
        
    def _screenshot(self):
        titles = pygetwindow.getAllTitles()
        
        # TODO: Remove debug prints
        print(f"Found windows:")
        for title in titles:
            print("Title: " + title)
            
        if "Warframe" not in titles:
            raise Exception("No running Warframe instance found")
        
        window = pygetwindow.getWindowsWithTitle("Warframe")[0]
        left, top = window.topleft
        right, bottom = window.bottomright
        
        print(f"Window bounds - Left: {left}, Top: {top}, Right: {right}, Bottom: {bottom}")
        pyautogui.screenshot(self.img_path)
        img = Image.open(self.img_path)
        img = img.crop((left, top, right, bottom))
        img.save(self.img_path)
        img.show(self.img_path)
        return img
        
    def _test(self):
        img = Image.open("./tmp_data/test_1440p.png")
        img_cropped = self._crop_image(img)
        img_cropped.show()
    
    def _crop_image(self, img):
        w = img.width
        h = img.height
        pl, pt, pr, pb = self._calculate_paddings(w, h)
        print(w, h)
        img=img.crop((pl, pt, w-pr, h-pb))
        return img
        
        
    # Calculate crop paddings so only item names are in image
    def _calculate_paddings(self, w, h):
        pl = w * self.PADDING_LEFT_RATIO
        pr = w * self.PADDING_RIGHT_RATIO
        pt = h * self.PADDING_TOP_RATIO
        pb = h * self.PADDING_BOTTOM_RATIO
        return pl, pt, pr, pb
    
    