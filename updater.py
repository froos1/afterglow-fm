from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

from PySide6.QtCore import QThread, Signal, QStandardPaths, QTimer, Qt
from update_utils import parse_version, extract_sha256, validate_github_download_url

from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QVBoxLayout,
)


# Releases must be publicly readable for an unauthenticated in-app update check.
# Do not put a personal access token in the application.
UPDATE_REPOSITORY = "froos1/afterglow-fm"
RELEASE_API_URL = f"https://api.github.com/repos/{UPDATE_REPOSITORY}/releases/latest"
MAX_INSTALLER_BYTES = 400 * 1024 * 1024
def _request(url: str, *, max_bytes: int, stream: bool = False):
    validate_github_download_url(url)
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "AFTERGLOW-FM-Updater",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    response = urllib.request.urlopen(request, timeout=30)
    final_url = response.geturl()
    validate_github_download_url(final_url)

    length_header = response.headers.get("Content-Length")
    expected_length = int(length_header) if length_header and length_header.isdigit() else None
    if expected_length is not None and expected_length > max_bytes:
        response.close()
        raise ValueError("Файл обновления слишком большой и не будет загружен.")

    if stream:
        return response, expected_length

    try:
        data = response.read(max_bytes + 1)
        if len(data) > max_bytes:
            raise ValueError("Ответ GitHub превышает допустимый размер.")
        return data
    finally:
        response.close()


class ReleaseCheckWorker(QThread):
    completed = Signal(dict)
    failed = Signal(str)

    def __init__(self, current_version: str, parent=None):
        super().__init__(parent)
        self.current_version = current_version

    def run(self):
        try:
            current_tuple = parse_version(self.current_version)
            payload = _request(RELEASE_API_URL, max_bytes=2 * 1024 * 1024)
            release = json.loads(payload.decode("utf-8"))

            if release.get("draft") or release.get("prerelease"):
                self.completed.emit({
                    "available": False,
                    "latest": self.current_version,
                    "message": "Нет опубликованного стабильного обновления.",
                })
                return

            tag = str(release.get("tag_name", "")).strip()
            latest_tuple = parse_version(tag)
            latest = tag.lstrip("v")

            if latest_tuple <= current_tuple:
                self.completed.emit({
                    "available": False,
                    "latest": latest,
                    "message": f"У тебя уже последняя версия AFTERGLOW FM ({self.current_version}).",
                })
                return

            installer_name = f"AFTERGLOW-FM-Setup-{latest}.exe"
            checksum_name = installer_name + ".sha256"
            assets = release.get("assets") or []
            installer_asset = next(
                (asset for asset in assets if asset.get("name") == installer_name),
                None,
            )
            checksum_asset = next(
                (asset for asset in assets if asset.get("name") == checksum_name),
                None,
            )

            if installer_asset is None:
                raise RuntimeError(
                    f"В релизе {tag} нет установщика {installer_name}."
                )

            installer_url = str(installer_asset.get("browser_download_url", ""))
            validate_github_download_url(installer_url)

            digest = None
            asset_digest = installer_asset.get("digest")
            if isinstance(asset_digest, str) and asset_digest.lower().startswith("sha256:"):
                digest = extract_sha256(asset_digest)

            checksum_url = None
            if checksum_asset is not None:
                checksum_url = str(checksum_asset.get("browser_download_url", ""))
                validate_github_download_url(checksum_url)

            if digest is None and checksum_url is None:
                raise RuntimeError(
                    "Релиз не содержит SHA-256 контрольную сумму. "
                    "Загрузка заблокирована, чтобы не устанавливать непроверенный файл."
                )

            notes = str(release.get("body") or "").strip()
            self.completed.emit({
                "available": True,
                "current": self.current_version,
                "latest": latest,
                "tag": tag,
                "name": str(release.get("name") or f"AFTERGLOW FM {tag}"),
                "notes": notes[:5000],
                "installer_name": installer_name,
                "installer_url": installer_url,
                "installer_size": int(installer_asset.get("size") or 0),
                "checksum_url": checksum_url,
                "digest": digest,
                "html_url": str(release.get("html_url") or ""),
            })
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                self.failed.emit(
                    "GitHub вернул 404 для latest release. Если репозиторий "
                    "AFTERGLOW FM приватный, приложение не может читать его "
                    "релизы без авторизации. Не добавляй токен в код программы."
                )
            elif exc.code == 403:
                self.failed.emit(
                    "GitHub ограничил запрос (403). Попробуй позже."
                )
            else:
                self.failed.emit(f"GitHub вернул HTTP {exc.code}.")
        except Exception as exc:
            self.failed.emit(str(exc))


class InstallerDownloadWorker(QThread):
    progress = Signal(int)
    completed = Signal(str)
    failed = Signal(str)

    def __init__(self, release_info: dict, parent=None):
        super().__init__(parent)
        self.release_info = dict(release_info)

    def run(self):
        installer_path = None
        try:
            expected_digest = self.release_info.get("digest")
            checksum_url = self.release_info.get("checksum_url")

            if checksum_url:
                checksum_bytes = _request(checksum_url, max_bytes=4096)
                checksum_text = checksum_bytes.decode("utf-8", errors="replace")
                sidecar_digest = extract_sha256(checksum_text)
                if sidecar_digest is None:
                    raise RuntimeError("В SHA-256 файле релиза не найдена контрольная сумма.")
                if expected_digest and expected_digest != sidecar_digest:
                    raise RuntimeError("Контрольные суммы GitHub API и SHA-256 файла не совпадают.")
                expected_digest = sidecar_digest

            if not expected_digest:
                raise RuntimeError("Не удалось получить SHA-256 контрольную сумму установщика.")

            app_data = QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation)
            base_dir = Path(app_data) if app_data else Path.home() / "AppData" / "Local" / "AFTERGLOW FM"
            update_dir = base_dir / "updates"
            update_dir.mkdir(parents=True, exist_ok=True)

            filename = Path(self.release_info["installer_name"]).name
            installer_path = update_dir / filename
            response, expected_length = _request(
                self.release_info["installer_url"],
                max_bytes=MAX_INSTALLER_BYTES,
                stream=True,
            )

            digest = hashlib.sha256()
            written = 0
            try:
                with installer_path.open("wb") as target:
                    while True:
                        chunk = response.read(1024 * 1024)
                        if not chunk:
                            break
                        written += len(chunk)
                        if written > MAX_INSTALLER_BYTES:
                            raise RuntimeError("Размер установщика превышает лимит.")
                        target.write(chunk)
                        digest.update(chunk)
                        if expected_length:
                            percent = min(99, int(written * 100 / expected_length))
                            self.progress.emit(percent)
            finally:
                response.close()

            if expected_length is not None and written != expected_length:
                raise RuntimeError("Загрузка установщика завершилась не полностью.")

            actual_digest = digest.hexdigest().lower()
            if actual_digest != expected_digest.lower():
                try:
                    installer_path.unlink(missing_ok=True)
                except OSError:
                    pass
                raise RuntimeError(
                    "SHA-256 установщика не совпадает. Файл удалён, установка отменена."
                )

            self.progress.emit(100)
            self.completed.emit(str(installer_path))
        except Exception as exc:
            if installer_path is not None:
                try:
                    installer_path.unlink(missing_ok=True)
                except OSError:
                    pass
            self.failed.emit(str(exc))


class UpdateDialog(QDialog):
    """GitHub release checker with checksum-verified Windows installer download."""

    def __init__(self, parent, current_version: str):
        super().__init__(parent)
        self.current_version = current_version
        self.release_info = None
        self.installer_path = None
        self.check_worker = None
        self.download_worker = None

        self.setObjectName("updateWindow")
        self.setWindowTitle("AFTERGLOW FM · UPDATE CENTER")
        self.setModal(True)
        self.setMinimumWidth(560)
        self.resize(620, 450)
        self.setStyleSheet("""
            QDialog#updateWindow { background:#15101c; color:#d9cbd5; border:1px solid #443048; }
            QLabel#updateHeading { color:#c27691; font-size:15px; font-weight:900; letter-spacing:2px; }
            QLabel#updateMuted { color:#92758f; font-size:10px; letter-spacing:1px; }
            QLabel#updateStatus { color:#dfc8d2; font-size:13px; font-weight:800; }
            QLabel#updateNotes { color:#bda9bd; background:#100d17; border:1px solid #302337; border-radius:8px; padding:10px; }
            QProgressBar { background:#100d17; border:1px solid #392b43; border-radius:5px; height:12px; text-align:center; color:#dfc8d2; }
            QProgressBar::chunk { background:#b96580; border-radius:4px; }
            QPushButton { background:#261d30; color:#d9c9d2; border:1px solid #402d48; border-radius:9px; padding:9px 13px; font-weight:700; }
            QPushButton:hover { background:#36233d; border-color:#b96580; }
            QPushButton:disabled { color:#76677c; background:#282231; }
            QPushButton#updatePrimary { background:#b96580; color:#241a2c; border:none; }
        """)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 16, 18, 15)
        outer.setSpacing(11)

        heading = QLabel("AFTERGLOW FM · UPDATE CENTER")
        heading.setObjectName("updateHeading")
        outer.addWidget(heading)

        current = QLabel(f"Установлена версия: {self.current_version}")
        current.setObjectName("updateMuted")
        outer.addWidget(current)

        self.status_label = QLabel("Проверяем GitHub Releases…")
        self.status_label.setObjectName("updateStatus")
        self.status_label.setWordWrap(True)
        outer.addWidget(self.status_label)

        self.notes_label = QLabel("")
        self.notes_label.setObjectName("updateNotes")
        self.notes_label.setWordWrap(True)
        self.notes_label.setTextFormat(Qt.PlainText)
        self.notes_label.setMinimumHeight(90)
        self.notes_label.setMaximumHeight(210)
        outer.addWidget(self.notes_label)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.hide()
        outer.addWidget(self.progress)

        check_row = QHBoxLayout()
        self.check_button = QPushButton("ПРОВЕРИТЬ СНОВА")
        self.check_button.clicked.connect(self.check_for_updates)
        check_row.addWidget(self.check_button)
        check_row.addStretch()
        self.close_button = QPushButton("ЗАКРЫТЬ")
        self.close_button.clicked.connect(self.reject)
        check_row.addWidget(self.close_button)
        outer.addLayout(check_row)

        action_row = QHBoxLayout()
        self.download_button = QPushButton("СКАЧАТЬ")
        self.download_button.setObjectName("updatePrimary")
        self.download_button.setEnabled(False)
        self.download_button.clicked.connect(self.download_update)
        action_row.addWidget(self.download_button)

        self.install_button = QPushButton("УСТАНОВИТЬ И ПЕРЕЗАПУСТИТЬ")
        self.install_button.setObjectName("updatePrimary")
        self.install_button.setEnabled(False)
        self.install_button.clicked.connect(self.install_update)
        action_row.addWidget(self.install_button, 1)
        outer.addLayout(action_row)

        hint = QLabel(
            "Установщик проверяется по SHA-256. Библиотека, плейлисты и EQ-пресеты "
            "хранятся отдельно от файлов программы."
        )
        hint.setObjectName("updateMuted")
        hint.setWordWrap(True)
        outer.addWidget(hint)

        self.check_for_updates()

    @property
    def is_busy(self):
        return any(
            worker is not None and worker.isRunning()
            for worker in (self.check_worker, self.download_worker)
        )

    def check_for_updates(self):
        if self.check_worker is not None and self.check_worker.isRunning():
            return

        self.release_info = None
        self.installer_path = None
        self.download_button.setEnabled(False)
        self.download_button.setText("СКАЧАТЬ")
        self.install_button.setEnabled(False)
        self.progress.hide()
        self.check_button.setEnabled(False)
        self.status_label.setText("Проверяем наличие новой версии…")
        self.notes_label.setText("Получаем информацию о последнем стабильном релизе.")
        self.check_worker = ReleaseCheckWorker(self.current_version, self)
        self.check_worker.completed.connect(self._on_check_completed)
        self.check_worker.failed.connect(self._on_check_failed)
        self.check_worker.finished.connect(lambda: self.check_button.setEnabled(True))
        self.check_worker.start()

    def _on_check_completed(self, info):
        if not info.get("available"):
            self.status_label.setText("✓ " + info.get("message", "Обновление не найдено."))
            self.notes_label.setText(
                f"Текущая версия: {self.current_version}\n"
                f"Последний релиз GitHub: {info.get('latest', '—')}"
            )
            self.release_info = None
            return

        self.release_info = info
        self.status_label.setText(
            f"Доступна новая версия: {info['latest']}  ·  текущая: {self.current_version}"
        )
        notes = info.get("notes") or "В этом релизе нет описания изменений."
        self.notes_label.setText(
            f"{info.get('name', 'AFTERGLOW FM update')}\n\n{notes}"
        )
        self.download_button.setEnabled(True)

    def _on_check_failed(self, message):
        self.status_label.setText("Не удалось проверить обновления.")
        self.notes_label.setText(message)
        self.release_info = None
        self.download_button.setEnabled(False)
        self.install_button.setEnabled(False)

    def download_update(self):
        if not self.release_info:
            return
        if self.download_worker is not None and self.download_worker.isRunning():
            return

        self.download_button.setEnabled(False)
        self.check_button.setEnabled(False)
        self.install_button.setEnabled(False)
        self.progress.setValue(0)
        self.progress.show()
        self.status_label.setText(f"Загружаем AFTERGLOW FM {self.release_info['latest']}…")
        self.notes_label.setText(
            "Загрузка установщика из GitHub Releases. После загрузки будет проверена SHA-256 сумма."
        )

        self.download_worker = InstallerDownloadWorker(self.release_info, self)
        self.download_worker.progress.connect(self.progress.setValue)
        self.download_worker.completed.connect(self._on_download_completed)
        self.download_worker.failed.connect(self._on_download_failed)
        self.download_worker.finished.connect(lambda: self.check_button.setEnabled(True))
        self.download_worker.start()

    def _on_download_completed(self, installer_path):
        self.installer_path = installer_path
        self.status_label.setText("✓ Установщик загружен и проверен.")
        self.notes_label.setText(
            f"Файл:\n{Path(installer_path).name}\n\n"
            "Контрольная сумма SHA-256 совпала. Можно запускать установку."
        )
        self.download_button.setText("СКАЧАНО")
        self.install_button.setEnabled(True)

    def _on_download_failed(self, message):
        self.status_label.setText("Не удалось скачать обновление.")
        self.notes_label.setText(message)
        self.download_button.setEnabled(bool(self.release_info))
        self.install_button.setEnabled(False)

    def install_update(self):
        if not self.installer_path or not os.path.isfile(self.installer_path):
            QMessageBox.warning(self, "Установщик не найден", "Скачай обновление ещё раз.")
            self.install_button.setEnabled(False)
            return

        if not getattr(sys, "frozen", False):
            QMessageBox.information(
                self,
                "Нужна установленная версия",
                "Автоматическая установка обновления доступна в установленной Windows-версии. "
                "При запуске из исходников обнови проект через Git и собери установщик.",
            )
            return

        answer = QMessageBox.question(
            self,
            "Установить обновление?",
            "AFTERGLOW FM закроется, чтобы установить новую версию. "
            "Музыкальная библиотека, плейлисты и сохранённые EQ-пресеты останутся на месте.\n\n"
            "Продолжить?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if answer != QMessageBox.Yes:
            return

        try:
            # Launch the signed-official GitHub release installer; Inno Setup
            # updates the existing per-user install in place.
            subprocess.Popen(
                [self.installer_path],
                cwd=str(Path(self.installer_path).parent),
                close_fds=True,
            )
        except Exception as exc:
            QMessageBox.warning(self, "Не удалось запустить установщик", str(exc))
            return

        self.status_label.setText("Установщик запущен. AFTERGLOW FM закрывается…")
        self.install_button.setEnabled(False)
        app = QApplication.instance()
        QTimer.singleShot(500, app.quit)

    def closeEvent(self, event):
        for worker in (self.check_worker, self.download_worker):
            if worker is not None and worker.isRunning():
                # Requests use bounded network timeouts; don't destroy a live QThread.
                event.ignore()
                self.status_label.setText("Дождись завершения текущей операции.")
                return
        event.accept()
