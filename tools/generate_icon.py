import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt
from PIL import Image
from artisha_glow.ui.widgets import BrandMark

app = QApplication([])
out = ROOT / 'src' / 'artisha_glow' / 'assets'
out.mkdir(parents=True, exist_ok=True)
mark = BrandMark(256)
pm = mark.grab()
png = out / 'app-icon-256.png'
pm.save(str(png))
im = Image.open(png).convert('RGBA')
im.save(out / 'app.ico', sizes=[(256,256),(128,128),(64,64),(48,48),(32,32),(24,24),(16,16)])
print('saved', png, 'and app.ico', im.size)
