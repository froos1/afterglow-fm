from pathlib import Path
import hashlib
import sys

try:
    from mutagen import File as MutagenFile
except ImportError:
    MutagenFile = None

APP_DIR = Path(__file__).resolve().parent
COVER_DIR = APP_DIR / "covers"


def _runtime_cover_dir():
    # Album artwork is user data; do not write into the install directory.
    if getattr(sys, "frozen", False):
        from PySide6.QtCore import QStandardPaths

        app_data = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
        if not app_data:
            app_data = str(Path.home() / "AppData" / "Roaming" / "AFTERGLOW FM")
        cover_dir = Path(app_data) / "covers"
    else:
        cover_dir = COVER_DIR

    cover_dir.mkdir(parents=True, exist_ok=True)
    return cover_dir

def _first_tag(tags, key, fallback):
    try:
        value = tags.get(key)
        if value:
            if isinstance(value, (list, tuple)):
                value = value[0]
            text = str(value).strip()
            if text:
                return text
    except Exception:
        pass
    return fallback

def read_metadata(file_path):
    path = Path(file_path).resolve()
    fallback_title = path.stem
    fallback_artist = "Unknown Artist"
    fallback_album = "Unknown Album"
    duration_ms = 0
    cover_path = ""

    if MutagenFile is not None:
        try:
            easy_audio = MutagenFile(str(path), easy=True)
            if easy_audio is not None:
                info = getattr(easy_audio, "info", None)
                if info and getattr(info, "length", None):
                    duration_ms = int(info.length * 1000)
                tags = getattr(easy_audio, "tags", None) or {}
                fallback_title = _first_tag(tags, "title", fallback_title)
                fallback_artist = _first_tag(tags, "artist", fallback_artist)
                fallback_album = _first_tag(tags, "album", fallback_album)
        except Exception:
            pass

        try:
            audio = MutagenFile(str(path))
            tags = getattr(audio, "tags", None)
            image_data = None
            if tags:
                # ID3 / MP3 artwork
                if hasattr(tags, "getall"):
                    pictures = tags.getall("APIC")
                    if pictures:
                        image_data = pictures[0].data
                # FLAC artwork
                if image_data is None and getattr(tags, "pictures", None):
                    image_data = tags.pictures[0].data
                # MP4 / M4A artwork
                if image_data is None:
                    covr = tags.get("covr") if hasattr(tags, "get") else None
                    if covr:
                        image_data = bytes(covr[0])
            if image_data:
                digest = hashlib.sha1(str(path).encode("utf-8")).hexdigest()
                suffix = ".jpg"
                if image_data.startswith(b"\\x89PNG"):
                    suffix = ".png"
                target = _runtime_cover_dir() / (digest + suffix)
                target.write_bytes(image_data)
                cover_path = str(target)
        except Exception:
            pass

    if " - " in path.stem and fallback_artist == "Unknown Artist":
        artist, title = path.stem.split(" - ", 1)
        fallback_artist = artist.strip() or fallback_artist
        if fallback_title == path.stem:
            fallback_title = title.strip() or fallback_title

    return {
        "path": str(path),
        "title": fallback_title,
        "artist": fallback_artist,
        "album": fallback_album,
        "duration_ms": duration_ms,
        "cover_path": cover_path,
    }
