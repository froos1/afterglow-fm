import faulthandler
import importlib
import sys
import tempfile
import traceback
from pathlib import Path

from version import APP_VERSION


def run_packaged_self_test():
    """Verify key imports in the frozen app and persist the exact failure."""
    report_path = Path(tempfile.gettempdir()) / "afterglow_fm_self_test.log"
    required_modules = [
        "unittest",
        "version",
        "playback",
        "updater",
        "numpy.testing",
        "scipy.signal",
        "av",
        "mutagen",
        "PySide6.QtCore",
        "PySide6.QtGui",
        "PySide6.QtWidgets",
        "PySide6.QtMultimedia",
        "ui",
    ]

    try:
        with report_path.open("w", encoding="utf-8") as report:
            try:
                # The report handle stays open while faulthandler is enabled.
                faulthandler.enable(file=report, all_threads=True)
                report.write("AFTERGLOW FM frozen-app self-test\n")
                report.write(f"Executable: {sys.executable}\n")
                report.flush()

                for module_name in required_modules:
                    report.write(f"CHECK {module_name} ... ")
                    report.flush()
                    try:
                        importlib.import_module(module_name)
                    except BaseException:
                        report.write("FAILED\n")
                        report.write(traceback.format_exc())
                        report.flush()
                        return 1
                    else:
                        report.write("OK\n")
                        report.flush()

                from ui import AfterglowWindow  # noqa: F401

                report.write("RESULT: SUCCESS\n")
                report.flush()
                return 0
            except BaseException:
                report.write("\nSELF-TEST FAILED\n")
                report.write(traceback.format_exc())
                report.flush()
                return 1
            finally:
                try:
                    faulthandler.disable()
                except Exception:
                    pass
    except BaseException:
        try:
            report_path.write_text(
                "SELF-TEST HARNESS FAILED\n" + traceback.format_exc(),
                encoding="utf-8",
            )
        except Exception:
            pass
        return 2


if "--self-test" in sys.argv:
    raise SystemExit(run_packaged_self_test())


from PySide6.QtWidgets import QApplication
from ui import AfterglowWindow


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("AFTERGLOW FM")
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName("AFTERGLOW")
    app.setStyle("Fusion")
    window = AfterglowWindow()
    window.show()
    sys.exit(app.exec())
