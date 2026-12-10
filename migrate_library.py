from __future__ import annotations

import shutil
import sqlite3
import sys
from pathlib import Path

from PySide6.QtCore import QCoreApplication, QStandardPaths


APP_ORG = "AFTERGLOW"
APP_NAME = "AFTERGLOW FM"


def main() -> int:
    QCoreApplication.setOrganizationName(APP_ORG)
    QCoreApplication.setApplicationName(APP_NAME)

    project_dir = Path(__file__).resolve().parent
    source_db = project_dir / "afterglow_library.db"
    source_covers = project_dir / "covers"

    if not source_db.is_file():
        print(f"Не найдена исходная база: {source_db}")
        return 1

    app_data_value = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
    if not app_data_value:
        print("Qt не смог определить папку AppDataLocation.")
        return 1

    app_data = Path(app_data_value)
    app_data.mkdir(parents=True, exist_ok=True)
    target_db = app_data / "afterglow_library.db"

    if target_db.exists():
        print(f"В установленной версии уже есть база: {target_db}")
        print("Чтобы не затереть существующую библиотеку, миграция остановлена.")
        print("Сначала сделай резервную копию. Для осознанной замены используй --overwrite.")
        if "--overwrite" not in sys.argv:
            return 2

    if target_db.exists():
        backup = target_db.with_suffix(".db.backup")
        shutil.copy2(target_db, backup)
        print(f"Резервная копия существующей базы: {backup}")

    shutil.copy2(source_db, target_db)
    print(f"База скопирована: {target_db}")

    target_covers = app_data / "covers"
    copied_covers = 0

    if source_covers.is_dir():
        target_covers.mkdir(parents=True, exist_ok=True)
        for source_file in source_covers.iterdir():
            if source_file.is_file():
                shutil.copy2(source_file, target_covers / source_file.name)
                copied_covers += 1

    # Update old development-folder cover paths to the new per-user AppData folder.
    updated_paths = 0
    with sqlite3.connect(target_db) as conn:
        columns = {
            row[1] for row in conn.execute("PRAGMA table_info(tracks)").fetchall()
        }
        if "cover_path" in columns:
            rows = conn.execute(
                "SELECT id, cover_path FROM tracks WHERE cover_path <> ''"
            ).fetchall()

            for track_id, old_path in rows:
                filename = Path(old_path).name
                new_path = target_covers / filename
                if new_path.is_file() and str(new_path) != old_path:
                    conn.execute(
                        "UPDATE tracks SET cover_path = ? WHERE id = ?",
                        (str(new_path), track_id),
                    )
                    updated_paths += 1
            conn.commit()

    print(f"Обложек скопировано: {copied_covers}")
    print(f"Путей к обложкам обновлено: {updated_paths}")
    print("Готово. Исходная база и исходные обложки не изменялись.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
