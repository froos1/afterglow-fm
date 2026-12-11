import sqlite3
import json
import sys
import shutil
from pathlib import Path

DB_PATH = Path(__file__).with_name("afterglow_library.db")


def _runtime_database_path():
    # Keep the development database beside the source code. In a frozen
    # Windows installation, write to the user's AppData directory instead
    # of the read-only/replaceable Program Files installation folder.
    if not getattr(sys, "frozen", False):
        return DB_PATH

    from PySide6.QtCore import QStandardPaths

    app_data = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
    if not app_data:
        app_data = str(Path.home() / "AppData" / "Roaming" / "AFTERGLOW")

    data_dir = Path(app_data)
    data_dir.mkdir(parents=True, exist_ok=True)

    # The application name changed from "AFTERGLOW FM" to "AFTERGLOW".
    # Import the old database and cached artwork once; never overwrite newer data.
    legacy_dir = data_dir.parent / "AFTERGLOW FM"
    target_db = data_dir / "afterglow_library.db"
    legacy_db = legacy_dir / "afterglow_library.db"
    if not target_db.exists() and legacy_db.is_file():
        shutil.copy2(legacy_db, target_db)

    for folder_name in ("covers", "custom_banners"):
        source = legacy_dir / folder_name
        target = data_dir / folder_name
        if source.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            for item in source.iterdir():
                destination = target / item.name
                if item.is_file() and not destination.exists():
                    shutil.copy2(item, destination)

    # Repoint saved album-art paths to the copied files in the new data folder.
    if target_db.is_file() and (data_dir / "covers").is_dir():
        try:
            with sqlite3.connect(target_db) as connection:
                rows = connection.execute(
                    "SELECT id, cover_path FROM tracks WHERE cover_path <> ''"
                ).fetchall()
                for track_id, cover_path in rows:
                    old_cover = Path(cover_path)
                    if old_cover.parent == legacy_dir / "covers":
                        new_cover = data_dir / "covers" / old_cover.name
                        if new_cover.is_file():
                            connection.execute(
                                "UPDATE tracks SET cover_path = ? WHERE id = ?",
                                (str(new_cover), track_id),
                            )
        except sqlite3.Error:
            # The normal schema initialization below will report real database issues.
            pass

    return target_db


class LibraryDB:
    def __init__(self):
        self.conn = sqlite3.connect(_runtime_database_path())
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self._initialize()

    def _initialize(self):
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS tracks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                path TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                artist TEXT NOT NULL DEFAULT 'Unknown Artist',
                album TEXT NOT NULL DEFAULT 'Unknown Album',
                duration_ms INTEGER NOT NULL DEFAULT 0,
                cover_path TEXT NOT NULL DEFAULT ''
            )
        """)
        # Preserve the existing library from the previous branded application.
        existing = {row["name"] for row in self.conn.execute("PRAGMA table_info(tracks)")}
        migrations = {
            "album": "ALTER TABLE tracks ADD COLUMN album TEXT NOT NULL DEFAULT 'Unknown Album'",
            "duration_ms": "ALTER TABLE tracks ADD COLUMN duration_ms INTEGER NOT NULL DEFAULT 0",
            "cover_path": "ALTER TABLE tracks ADD COLUMN cover_path TEXT NOT NULL DEFAULT ''",
        }
        for column, sql in migrations.items():
            if column not in existing:
                self.conn.execute(sql)

        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS playlists (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE COLLATE NOCASE
            )
        """)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS playlist_tracks (
                playlist_id INTEGER NOT NULL,
                track_id INTEGER NOT NULL,
                position INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (playlist_id, track_id),
                FOREIGN KEY (playlist_id) REFERENCES playlists(id) ON DELETE CASCADE,
                FOREIGN KEY (track_id) REFERENCES tracks(id) ON DELETE CASCADE
            )
        """)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS favorites (
                track_id INTEGER PRIMARY KEY,
                FOREIGN KEY (track_id) REFERENCES tracks(id) ON DELETE CASCADE
            )
        """)
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS eq_presets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL UNIQUE COLLATE NOCASE,
                eq_values TEXT NOT NULL,
                effects TEXT NOT NULL,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        self.conn.commit()

    @staticmethod
    def _track_tuple(row):
        return (
            row["id"], row["path"], row["title"], row["artist"],
            row["album"], row["duration_ms"], row["cover_path"]
        )

    def add_track(self, metadata):
        self.conn.execute("""
            INSERT OR IGNORE INTO tracks(path, title, artist, album, duration_ms, cover_path)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            metadata["path"], metadata["title"], metadata["artist"],
            metadata["album"], metadata["duration_ms"], metadata["cover_path"]
        ))
        self.conn.commit()

    def all_tracks(self):
        rows = self.conn.execute("""
            SELECT * FROM tracks ORDER BY artist COLLATE NOCASE, title COLLATE NOCASE
        """).fetchall()
        return [self._track_tuple(row) for row in rows]

    def get_track(self, track_id):
        row = self.conn.execute("SELECT * FROM tracks WHERE id = ?", (track_id,)).fetchone()
        return self._track_tuple(row) if row else None

    def favorites(self):
        rows = self.conn.execute("""
            SELECT t.* FROM tracks t JOIN favorites f ON f.track_id = t.id
            ORDER BY t.artist COLLATE NOCASE, t.title COLLATE NOCASE
        """).fetchall()
        return [self._track_tuple(row) for row in rows]

    def is_favorite(self, track_id):
        return self.conn.execute(
            "SELECT 1 FROM favorites WHERE track_id = ?", (track_id,)
        ).fetchone() is not None

    def toggle_favorite(self, track_id):
        if self.is_favorite(track_id):
            self.conn.execute("DELETE FROM favorites WHERE track_id = ?", (track_id,))
            result = False
        else:
            self.conn.execute("INSERT OR IGNORE INTO favorites(track_id) VALUES (?)", (track_id,))
            result = True
        self.conn.commit()
        return result

    def remove_track(self, track_id):
        self.conn.execute("DELETE FROM tracks WHERE id = ?", (track_id,))
        self.conn.commit()

    def create_playlist(self, name):
        name = name.strip()
        if not name:
            return None
        cursor = self.conn.execute("INSERT OR IGNORE INTO playlists(name) VALUES (?)", (name,))
        self.conn.commit()
        row = self.conn.execute("SELECT id FROM playlists WHERE name = ? COLLATE NOCASE", (name,)).fetchone()
        return row["id"] if row else None

    def playlists(self):
        return self.conn.execute("SELECT id, name FROM playlists ORDER BY name COLLATE NOCASE").fetchall()

    def delete_playlist(self, playlist_id):
        self.conn.execute("DELETE FROM playlists WHERE id = ?", (playlist_id,))
        self.conn.commit()

    def add_to_playlist(self, playlist_id, track_id):
        row = self.conn.execute(
            "SELECT COALESCE(MAX(position), -1) + 1 AS next_pos FROM playlist_tracks WHERE playlist_id = ?",
            (playlist_id,)
        ).fetchone()
        self.conn.execute("""
            INSERT OR IGNORE INTO playlist_tracks(playlist_id, track_id, position)
            VALUES (?, ?, ?)
        """, (playlist_id, track_id, row["next_pos"]))
        self.conn.commit()

    def remove_from_playlist(self, playlist_id, track_id):
        self.conn.execute(
            "DELETE FROM playlist_tracks WHERE playlist_id = ? AND track_id = ?",
            (playlist_id, track_id)
        )
        self.conn.commit()

    def playlist_tracks(self, playlist_id):
        rows = self.conn.execute("""
            SELECT t.* FROM tracks t
            JOIN playlist_tracks pt ON pt.track_id = t.id
            WHERE pt.playlist_id = ?
            ORDER BY pt.position, t.title COLLATE NOCASE
        """, (playlist_id,)).fetchall()
        return [self._track_tuple(row) for row in rows]

    # User-created equalizer presets
    def eq_presets(self):
        return self.conn.execute(
            "SELECT id, name, updated_at FROM eq_presets ORDER BY name COLLATE NOCASE"
        ).fetchall()

    def get_eq_preset(self, name):
        row = self.conn.execute(
            "SELECT name, eq_values, effects FROM eq_presets WHERE name = ? COLLATE NOCASE",
            (name,)
        ).fetchone()
        if row is None:
            return None
        try:
            eq_values = json.loads(row["eq_values"])
            effects = json.loads(row["effects"])
        except (TypeError, ValueError, json.JSONDecodeError):
            return None
        if not isinstance(eq_values, list) or len(eq_values) != 5 or not isinstance(effects, dict):
            return None
        return {
            "name": row["name"],
            "eq": [int(max(-12, min(12, float(value)))) for value in eq_values],
            "fx": {
                "space": int(max(0, min(100, float(effects.get("space", 0))))),
                "warmth": int(max(0, min(100, float(effects.get("warmth", 0))))),
                "width": int(max(50, min(150, float(effects.get("width", 100))))),
            }
        }

    def save_eq_preset(self, name, eq_values, effects):
        name = " ".join(str(name).strip().split())
        if not name:
            raise ValueError("Preset name cannot be empty.")
        if len(name) > 40:
            raise ValueError("Preset name must be 40 characters or fewer.")
        if len(eq_values) != 5:
            raise ValueError("An EQ preset must contain exactly five frequency bands.")

        safe_eq = [int(max(-12, min(12, float(value)))) for value in eq_values]
        safe_fx = {
            "space": int(max(0, min(100, float(effects.get("space", 0))))),
            "warmth": int(max(0, min(100, float(effects.get("warmth", 0))))),
            "width": int(max(50, min(150, float(effects.get("width", 100))))),
        }
        self.conn.execute("""
            INSERT INTO eq_presets(name, eq_values, effects, updated_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(name) DO UPDATE SET
                eq_values = excluded.eq_values,
                effects = excluded.effects,
                updated_at = CURRENT_TIMESTAMP
        """, (name, json.dumps(safe_eq), json.dumps(safe_fx)))
        self.conn.commit()
        return name

    def delete_eq_preset(self, name):
        self.conn.execute(
            "DELETE FROM eq_presets WHERE name = ? COLLATE NOCASE", (name,)
        )
        self.conn.commit()

    def close(self):
        self.conn.close()
