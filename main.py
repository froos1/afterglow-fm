import sys


def run_packaged_self_test():
    # Keep these imports explicit: this switch is also used by the Windows
    # GitHub Actions runner to verify that PyInstaller bundled every dependency.
    import unittest
    import numpy.testing
    import scipy.signal
    import av
    import mutagen

    from ui import AfterglowWindow  # noqa: F401

    return 0


if "--self-test" in sys.argv:
    raise SystemExit(run_packaged_self_test())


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
