# main.py
from PySide6.QtWidgets import QApplication, QMainWindow, QTabWidget
from audio_converter import AudioConverter
from video_converter import VideoConverter
import sys, os

if sys.platform == "darwin":
    os.environ["QT_MAC_WANTS_LAYER"] = "1"

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("°❀⋆.ೃ࿔*:･°❀⋆.ೃ࿔*:･Media Converter°❀⋆.ೃ࿔*:･°❀⋆.ೃ࿔*:･")
        self.resize(900, 600)

        self.audio_tab = AudioConverter()
        self.video_tab = VideoConverter()

        tabs = QTabWidget()
        tabs.addTab(self.audio_tab, "🎵 Audio")
        tabs.addTab(self.video_tab, "🎬 Video")

        self.setCentralWidget(tabs)
    
    def closeEvent(self, event):
        self.audio_tab.closeEvent(event)
        self.video_tab.closeEvent(event)
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())