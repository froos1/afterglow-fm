import faulthandler
import importlib
import sys
import shutil
import tempfile
import traceback
from pathlib import Path

from version import APP_VERSION


def run_packaged_self_test():
    """Verify key imports in the frozen app and persist the exact failure."""
    report_path = Path(tempfile.gettempdir()) / "afterglow_self_test.log"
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
                report.write("AFTERGLOW frozen-app self-test\n")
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
from PySide6.QtCore import QSettings, QStandardPaths
from ui import AfterglowWindow


def migrate_legacy_settings():
    """Copy UI preferences from the old application identity without overwriting new values."""
    try:
        legacy = QSettings("AFTERGLOW", "AFTERGLOW FM")
        current = QSettings("AFTERGLOW", "AFTERGLOW")
        for key in legacy.allKeys():
            if not current.contains(key):
                current.setValue(key, legacy.value(key))
        current.sync()

        new_data = Path(QStandardPaths.writableLocation(QStandardPaths.AppDataLocation))
        old_data = new_data.parent / "AFTERGLOW FM"
        if old_data.is_dir():
            new_data.mkdir(parents=True, exist_ok=True)
            for folder_name in ("covers", "custom_banners"):
                source = old_data / folder_name
                destination = new_data / folder_name
                if source.is_dir():
                    destination.mkdir(parents=True, exist_ok=True)
                    for item in source.iterdir():
                        target = destination / item.name
                        if item.is_file() and not target.exists():
                            shutil.copy2(item, target)

        old_local = Path.home() / "AppData" / "Local" / "AFTERGLOW FM"
        new_local = Path.home() / "AppData" / "Local" / "AFTERGLOW"
        old_updates = old_local / "updates"
        new_updates = new_local / "updates"
        if old_updates.is_dir():
            new_updates.mkdir(parents=True, exist_ok=True)
            for item in old_updates.iterdir():
                target = new_updates / item.name
                if item.is_file() and not target.exists():
                    shutil.copy2(item, target)
    except Exception:
        # Preference migration must never prevent the player from opening.
        pass


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("AFTERGLOW")
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName("AFTERGLOW")
    app.setStyle("Fusion")
    migrate_legacy_settings()
    window = AfterglowWindow()
    window.show()
    sys.exit(app.exec())
