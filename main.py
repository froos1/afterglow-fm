import sys
from PySide6.QtWidgets import QApplication
from ui import AfterglowWindow

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("AFTERGLOW FM")
    app.setOrganizationName("AFTERGLOW")
    app.setStyle("Fusion")
    window = AfterglowWindow()
    window.show()
    sys.exit(app.exec())
