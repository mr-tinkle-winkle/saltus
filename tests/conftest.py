import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("SALTUS_SOUND", "off")          # test_sound.py tests the real engine
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
