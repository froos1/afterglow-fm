import random
import os
import shutil
import uuid
from pathlib import Path

from PySide6.QtCore import Qt, QSettings, QStandardPaths, QTimer
from PySide6.QtGui import QPixmap, QAction
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFileDialog, QLineEdit, QListWidget, QListWidgetItem, QFrame, QSlider,
    QTableWidget, QTableWidgetItem, QHeaderView, QMessageBox, QMenu,
    QInputDialog, QSizePolicy, QComboBox, QDialog, QCheckBox, QFormLayout
)
from database import LibraryDB
from metadata import read_metadata
from widgets import SunsetScene, VhsVisualizer, StiffRotaryKnob
from audio_engine import AudioEngine
from playback import choose_next_track
from updater import UpdateDialog
from version import APP_VERSION

AUDIO_FILTER = "Audio files (*.mp3 *.wav *.flac *.m4a *.aac *.ogg);;All files (*)"

STYLESHEET = """
* { font-family: 'Segoe UI', 'Arial'; }
QMainWindow, QWidget#root { background: #100d17; color: #d9cbd5; }
QFrame#sidebar { background: #17121e; border-right: 1px solid #302337; }
QFrame#topbar { background: #17121e; border: 1px solid #302337; border-radius: 14px; }
QFrame#player { background: #18121f; border: 1px solid #39283f; border-radius: 18px; }
QDialog#eqWindow { background: #18121f; color: #d9cbd5; border: 1px solid #443048; }
QDialog#bannerWindow { background: #15101c; color: #d9cbd5; border: 1px solid #443048; }
QLabel#settingsHint { color: #92758f; font-size: 10px; }
QCheckBox { color:#bda9bd; spacing:8px; }
QCheckBox::indicator { width:15px; height:15px; border:1px solid #60435f; border-radius:4px; background:#17111f; }
QCheckBox::indicator:checked { background:#a95573; border-color:#c27691; }
QFrame#eqGroup { background: #120e19; border: 1px solid #302337; border-radius: 12px; }
QComboBox { background:#100d17; color:#ffe7e4; border:1px solid #402d48; border-radius:8px; padding:7px 10px; min-width:140px; }
QComboBox QAbstractItemView { background:#201827; color:#d9cbd5; selection-background-color:#36233d; }
QLabel#brand { color: #b96580; font-size: 24px; font-weight: 900; letter-spacing: 3px; }
QLabel#eyebrow { color: #92758f; font-size: 10px; letter-spacing: 2px; }
QLabel#section { color: #dfc8d2; font-size: 22px; font-weight: 800; }
QLabel#muted { color: #8f7896; }
QPushButton {
  background: #261d30; color: #d9c9d2; border: 1px solid #402d48;
  border-radius: 10px; padding: 9px 12px; font-weight: 700;
}
QPushButton:hover { background: #36233d; border-color: #b96580; }
QPushButton:disabled { color: #76677c; background: #282231; }
QPushButton#primary { background: #b96580; color: #241a2c; border: none; }
QPushButton#primary:hover { background: #ca8092; }
QPushButton#transport { border-radius: 21px; min-width: 40px; min-height: 40px; padding: 4px; font-size: 15px; }
QPushButton#play { background: #b96580; color: #251b2c; border-radius: 26px; min-width: 52px; min-height: 52px; font-size: 19px; }
QPushButton#mode { padding: 7px 9px; color: #9e819e; }
QPushButton#mode[active="true"] { color: #bd718b; border-color: #bd718b; }
QLineEdit { background: #100d17; color: #dfd1da; border: 1px solid #392b43; border-radius: 10px; padding: 11px 14px; }
QListWidget { background: transparent; border: none; color: #a28ca9; outline: 0; }
QListWidget::item { padding: 9px 9px; border-radius: 8px; }
QListWidget::item:selected { background: #36233d; color: #b96e88; }
QTableWidget { background: #15111e; alternate-background-color: #191321; border: 1px solid #302337; border-radius: 12px; gridline-color: #292033; color: #d3c4cf; selection-background-color: #36233d; }
QHeaderView::section { background: #201827; color: #91748f; border: none; padding: 10px; font-size: 10px; font-weight: 800; letter-spacing: 1px; }
QSlider::groove:horizontal { height: 5px; background: #392b43; border-radius: 2px; }
QSlider::sub-page:horizontal { background: #b96580; border-radius: 2px; }
QSlider::handle:horizontal { background: #d9b8c5; width: 12px; margin: -4px 0; border-radius: 6px; }
QMenu { background:#201827; color:#d9cbd5; border:1px solid #402d48; }
QMenu::item:selected { background:#36233d; }
"""




class BannerAppearanceWindow(QDialog):
    """Persistent settings UI for the banner image and its animation."""
    ANIMATIONS = [
        ("Без анимации", "none"),
        ("Медленный zoom", "zoom"),
        ("Плавная панорама", "pan"),
        ("VHS-мерцание", "flicker"),
        ("Лёгкий glitch", "glitch"),
    ]

    def __init__(self, owner):
        super().__init__(owner, Qt.Window)
        self.owner = owner
        self.setObjectName("bannerWindow")
        self.setWindowTitle("AFTERGLOW FM · BACKGROUND STUDIO")
        self.setModal(False)
        self.setFixedSize(470, 475)
        self.setStyleSheet(STYLESHEET)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 13, 16, 13)
        outer.setSpacing(10)

        title = QLabel("BACKGROUND STUDIO")
        title.setStyleSheet("color:#c27691; font-size:14px; font-weight:900; letter-spacing:2px;")
        outer.addWidget(title)
        hint = QLabel("ЗАГРУЗИ СВОЮ КАРТИНКУ И ВЫБЕРИ ДВИЖЕНИЕ")
        hint.setObjectName("settingsHint")
        outer.addWidget(hint)

        self.preview = QLabel("Предпросмотр фона")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setFixedHeight(132)
        self.preview.setStyleSheet(
            "background:#100d17; border:1px solid #443048; border-radius:9px; color:#92758f;"
        )
        outer.addWidget(self.preview)
        self.refresh_preview()

        image_buttons = QHBoxLayout()
        choose = QPushButton("＋  ВЫБРАТЬ КАРТИНКУ")
        choose.setObjectName("primary")
        choose.clicked.connect(owner.choose_banner_image)
        image_buttons.addWidget(choose)
        reset = QPushButton("СБРОСИТЬ")
        reset.clicked.connect(owner.reset_banner_image)
        image_buttons.addWidget(reset)
        outer.addLayout(image_buttons)

        form = QFormLayout()
        form.setHorizontalSpacing(14)
        form.setVerticalSpacing(9)

        self.fit_combo = QComboBox()
        self.fit_combo.addItem("Заполнить область", "fill")
        self.fit_combo.addItem("Вписать целиком", "fit")
        form.addRow("Отображение", self.fit_combo)

        self.animation_combo = QComboBox()
        for label, key in self.ANIMATIONS:
            self.animation_combo.addItem(label, key)
        form.addRow("Анимация", self.animation_combo)

        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setRange(1, 100)
        self.speed_value = QLabel("45%")
        speed_row = QHBoxLayout()
        speed_row.addWidget(self.speed_slider, 1)
        speed_row.addWidget(self.speed_value)
        form.addRow("Скорость", speed_row)

        self.intensity_slider = QSlider(Qt.Horizontal)
        self.intensity_slider.setRange(0, 100)
        self.intensity_value = QLabel("35%")
        intensity_row = QHBoxLayout()
        intensity_row.addWidget(self.intensity_slider, 1)
        intensity_row.addWidget(self.intensity_value)
        form.addRow("Интенсивность", intensity_row)

        outer.addLayout(form)

        self.scanlines_check = QCheckBox("Тонкие VHS-полосы")
        outer.addWidget(self.scanlines_check)

        foot = QLabel("Настройки сохраняются автоматически.")
        foot.setObjectName("settingsHint")
        outer.addWidget(foot)

        close_row = QHBoxLayout()
        close_row.addStretch()
        close_btn = QPushButton("ГОТОВО")
        close_btn.clicked.connect(self.hide)
        close_row.addWidget(close_btn)
        outer.addLayout(close_row)

        self.fit_combo.currentIndexChanged.connect(owner.on_banner_options_changed)
        self.animation_combo.currentIndexChanged.connect(owner.on_banner_options_changed)
        self.speed_slider.valueChanged.connect(self._speed_changed)
        self.intensity_slider.valueChanged.connect(self._intensity_changed)
        self.scanlines_check.toggled.connect(owner.on_banner_options_changed)

    def load_values(self, settings):
        animation = str(settings.value("banner/animation", "none"))
        fit_mode = str(settings.value("banner/fit_mode", "fill"))
        speed = int(settings.value("banner/speed", 45))
        intensity = int(settings.value("banner/intensity", 35))
        scanlines = settings.value("banner/scanlines", True, type=bool)

        self.animation_combo.setCurrentIndex(
            max(0, self.animation_combo.findData(animation))
        )
        self.fit_combo.setCurrentIndex(
            max(0, self.fit_combo.findData(fit_mode))
        )
        self.speed_slider.setValue(max(1, min(100, speed)))
        self.intensity_slider.setValue(max(0, min(100, intensity)))
        self.scanlines_check.setChecked(scanlines)
        self._speed_changed(self.speed_slider.value())
        self._intensity_changed(self.intensity_slider.value())

    def _speed_changed(self, value):
        self.speed_value.setText(f"{value}%")
        self.owner.on_banner_options_changed()

    def _intensity_changed(self, value):
        self.intensity_value.setText(f"{value}%")
        self.owner.on_banner_options_changed()

    def refresh_preview(self):
        pixmap = self.owner.scene.background
        if not pixmap.isNull():
            self.preview.setPixmap(
                pixmap.scaled(
                    self.preview.size(),
                    Qt.KeepAspectRatioByExpanding,
                    Qt.SmoothTransformation,
                )
            )
            self.preview.setText("")
        else:
            self.preview.setPixmap(QPixmap())
            self.preview.setText("Не удалось загрузить изображение")

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh_preview()

    def closeEvent(self, event):
        if hasattr(self.owner, "banner_settings_btn"):
            self.owner.banner_settings_btn.setText("🖼  BACKGROUND")
        event.accept()


class EqualizerWindow(QDialog):
    """Compact floating EQ/FX window. Closing it hides it without resetting audio settings."""
    def __init__(self, parent=None):
        super().__init__(parent, Qt.Window)
        self.setObjectName("eqWindow")
        self.setWindowTitle("AFTERGLOW FM  ·  ANALOG EQ + FX")
        self.setModal(False)
        self.setFixedSize(750, 275)

    def closeEvent(self, event):
        owner = self.parent()
        if owner is not None and hasattr(owner, "eq_toggle_btn"):
            owner.eq_toggle_btn.setText("🎛  OPEN EQUALIZER")
        event.accept()




class AfterglowWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"AFTERGLOW FM — Local Music Player · v{APP_VERSION}")
        self.resize(1320, 840)
        self.setMinimumSize(1000, 680)
        self.db = LibraryDB()
        self.all_tracks_cache = []
        self.visible_tracks = []
        self.current_view = ("library", None)
        self.current_track_id = None
        self.is_seeking = False
        self.shuffle = False
        self.repeat_mode = "off"
        self._auto_advance_pending = False
        self.auto_advance_timer = QTimer(self)
        self.auto_advance_timer.setSingleShot(True)
        self.auto_advance_timer.timeout.connect(self.on_track_finished)

        self.player = AudioEngine(self)
        self.player.positionChanged.connect(self.update_position)
        self.player.durationChanged.connect(self.update_duration)
        self.player.stateChanged.connect(self.update_play_button)
        self.player.finished.connect(self.schedule_track_advance)
        self.player.errorOccurred.connect(self.show_player_error)

        self.build_ui()
        self.player.audioChunk.connect(self.visualizer.push_pcm_samples)

        self.refresh_everything()
        self.statusBar().showMessage(
            "LIVE SPECTRUM READY  ·  PLAY A TRACK", 5000
        )

    def build_ui(self):
        self.setStyleSheet(STYLESHEET)
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(238)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(19, 25, 17, 18)
        side.setSpacing(10)

        brand = QLabel("AFTERGLOW")
        brand.setObjectName("brand")
        side.addWidget(brand)
        fm = QLabel("FM  ·  LOS ANGELES, 1986")
        fm.setObjectName("eyebrow")
        side.addWidget(fm)
        side.addSpacing(25)

        nav_label = QLabel("YOUR SPACE")
        nav_label.setObjectName("eyebrow")
        side.addWidget(nav_label)
        self.nav_library = QPushButton("♫   MY LIBRARY")
        self.nav_library.setStyleSheet("text-align:left;")
        self.nav_library.clicked.connect(self.show_library)
        side.addWidget(self.nav_library)
        self.nav_favorites = QPushButton("♡   FAVORITES")
        self.nav_favorites.setStyleSheet("text-align:left;")
        self.nav_favorites.clicked.connect(self.show_favorites)
        side.addWidget(self.nav_favorites)

        self.update_button = QPushButton("↻   SOFTWARE UPDATES")
        self.update_button.setStyleSheet("text-align:left;")
        self.update_button.setToolTip("Check for a newer AFTERGLOW FM release")
        self.update_button.clicked.connect(self.open_update_center)
        side.addWidget(self.update_button)

        playlist_head = QHBoxLayout()
        playlist_label = QLabel("YOUR MIXTAPES")
        playlist_label.setObjectName("eyebrow")
        playlist_head.addWidget(playlist_label)
        playlist_head.addStretch()
        add_playlist = QPushButton("+")
        add_playlist.setFixedSize(28, 28)
        add_playlist.setToolTip("Create a playlist")
        add_playlist.clicked.connect(self.create_playlist)
        playlist_head.addWidget(add_playlist)
        side.addLayout(playlist_head)
        self.playlist_list = QListWidget()
        self.playlist_list.setMaximumHeight(210)
        self.playlist_list.itemClicked.connect(self.on_playlist_clicked)
        side.addWidget(self.playlist_list)
        side.addStretch()

        night = QLabel("✦  AFTER HOURS RADIO")
        night.setObjectName("eyebrow")
        side.addWidget(night)
        quote = QLabel("“Somewhere between\nthe sunset and the\ncity lights.”")
        quote.setStyleSheet("color:#e0b5b4; font-size:13px;")
        side.addWidget(quote)
        outer.addWidget(sidebar)

        main = QVBoxLayout()
        main.setContentsMargins(26, 22, 26, 18)
        main.setSpacing(14)
        outer.addLayout(main, 1)

        top = QFrame()
        top.setObjectName("topbar")
        top_layout = QHBoxLayout(top)
        top_layout.setContentsMargins(14, 9, 14, 9)
        self.search = QLineEdit()
        self.search.setPlaceholderText("⌕   Search tracks, artists, albums...")
        self.search.textChanged.connect(self.apply_filter)
        top_layout.addWidget(self.search, 1)
        self.clock = QLabel()
        self.clock.setObjectName("eyebrow")
        top_layout.addWidget(self.clock)
        main.addWidget(top)

        page_head = QHBoxLayout()
        page_titles = QVBoxLayout()
        self.page_title = QLabel("YOUR SOUNDTRACK")
        self.page_title.setObjectName("section")
        self.page_subtitle = QLabel("A PERSONAL RADIO FOR AFTER DARK")
        self.page_subtitle.setObjectName("eyebrow")
        page_titles.addWidget(self.page_title)
        page_titles.addWidget(self.page_subtitle)
        page_head.addLayout(page_titles)
        page_head.addStretch()
        self.eq_toggle_btn = QPushButton("🎛  OPEN EQUALIZER")
        self.eq_toggle_btn.clicked.connect(self.toggle_eq_panel)
        page_head.addWidget(self.eq_toggle_btn, alignment=Qt.AlignBottom)
        self.banner_settings_btn = QPushButton("🖼  BACKGROUND")
        self.banner_settings_btn.clicked.connect(self.open_banner_settings)
        page_head.addWidget(self.banner_settings_btn, alignment=Qt.AlignBottom)
        self.import_btn = QPushButton("＋  IMPORT TRACKS")
        self.import_btn.setObjectName("primary")
        self.import_btn.clicked.connect(self.import_tracks)
        page_head.addWidget(self.import_btn, alignment=Qt.AlignBottom)
        main.addLayout(page_head)

        self.scene = SunsetScene()
        self.scene.setFixedHeight(250)
        main.addWidget(self.scene)

        self.banner_settings = QSettings("AFTERGLOW", "AFTERGLOW FM")
        self.apply_saved_banner_settings()
        self.banner_window = self.build_banner_window()

        # The EQ/FX controls live in their own compact floating window.
        self.eq_window = self.build_eq_window()

        tools_row = QHBoxLayout()
        self.library_caption = QLabel("THE LIBRARY")
        self.library_caption.setStyleSheet("font-size:15px; font-weight:800; color:#dfc8d2;")
        tools_row.addWidget(self.library_caption)
        self.track_count = QLabel("0 TRACKS")
        self.track_count.setObjectName("eyebrow")
        tools_row.addWidget(self.track_count)
        tools_row.addStretch()
        self.add_to_playlist_btn = QPushButton("＋  ADD TO MIXTAPE")
        self.add_to_playlist_btn.clicked.connect(self.add_selected_to_playlist)
        tools_row.addWidget(self.add_to_playlist_btn)
        self.remove_btn = QPushButton("REMOVE")
        self.remove_btn.clicked.connect(self.remove_selected)
        tools_row.addWidget(self.remove_btn)
        main.addLayout(tools_row)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["TRACK", "ARTIST", "ALBUM", "TIME"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.cellDoubleClicked.connect(self.play_table_row)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.table_context_menu)
        main.addWidget(self.table, 1)

        playerbar = QFrame()
        playerbar.setObjectName("player")
        p = QHBoxLayout(playerbar)
        p.setContentsMargins(14, 11, 14, 11)
        p.setSpacing(12)

        self.art = QLabel("♫")
        self.art.setAlignment(Qt.AlignCenter)
        self.art.setFixedSize(58, 58)
        self.art.setStyleSheet(
            "background:qlineargradient(x1:0,y1:1,x2:1,y2:0,"
            "stop:0 #542b50,stop:1 #e78a79); border-radius:10px;"
            "color:#fff0df; font-size:27px;"
        )
        self.art.setToolTip("Current track artwork")
        p.addWidget(self.art)

        info = QVBoxLayout()
        self.now_title = QLabel("Nothing playing")
        self.now_title.setStyleSheet("font-weight:800; color:#dfd1da;")
        self.now_artist = QLabel("Import your first tracks to begin")
        self.now_artist.setObjectName("muted")
        self.now_album = QLabel("AFTERGLOW FM")
        self.now_album.setObjectName("eyebrow")
        info.addWidget(self.now_title)
        info.addWidget(self.now_artist)
        info.addWidget(self.now_album)
        info.setSpacing(3)
        p.addLayout(info, 2)

        self.visualizer = VhsVisualizer()
        self.visualizer.setFixedSize(142, 52)
        self.visualizer.setToolTip("Live spectrum · reacts to the track's frequencies")
        p.addWidget(self.visualizer)

        self.prev_btn = QPushButton("|◀")
        self.prev_btn.setObjectName("transport")
        self.prev_btn.clicked.connect(self.previous_track)
        p.addWidget(self.prev_btn)
        self.play_btn = QPushButton("▶")
        self.play_btn.setObjectName("play")
        self.play_btn.clicked.connect(self.toggle_play)
        p.addWidget(self.play_btn)
        self.next_btn = QPushButton("▶|")
        self.next_btn.setObjectName("transport")
        self.next_btn.clicked.connect(self.next_track)
        p.addWidget(self.next_btn)

        timeline = QVBoxLayout()
        times = QHBoxLayout()
        self.elapsed = QLabel("0:00")
        self.elapsed.setObjectName("eyebrow")
        self.total = QLabel("0:00")
        self.total.setObjectName("eyebrow")
        times.addWidget(self.elapsed)
        times.addStretch()
        times.addWidget(self.total)
        timeline.addLayout(times)
        self.seek = QSlider(Qt.Horizontal)
        self.seek.setRange(0, 0)
        self.seek.sliderPressed.connect(self.start_seek)
        self.seek.sliderReleased.connect(self.finish_seek)
        timeline.addWidget(self.seek)
        p.addLayout(timeline, 2)

        self.favorite_btn = QPushButton("♡")
        self.favorite_btn.setToolTip("Add to favorites")
        self.favorite_btn.clicked.connect(self.toggle_current_favorite)
        p.addWidget(self.favorite_btn)
        self.shuffle_btn = QPushButton("⤨")
        self.shuffle_btn.setObjectName("mode")
        self.shuffle_btn.clicked.connect(self.toggle_shuffle)
        p.addWidget(self.shuffle_btn)
        self.repeat_btn = QPushButton("↻")
        self.repeat_btn.setObjectName("mode")
        self.repeat_btn.clicked.connect(self.toggle_repeat)
        self.repeat_btn.setToolTip("Repeat off")
        p.addWidget(self.repeat_btn)
        volume_label = QLabel("VOL")
        volume_label.setObjectName("eyebrow")
        p.addWidget(volume_label)
        self.volume = QSlider(Qt.Horizontal)
        self.volume.setFixedWidth(70)
        self.volume.setRange(0, 100)
        self.volume.setValue(72)
        self.volume.valueChanged.connect(lambda value: self.player.set_volume(value / 100))
        p.addWidget(self.volume)
        main.addWidget(playerbar)



    def open_update_center(self):
        dialog = UpdateDialog(self, APP_VERSION)
        self.update_dialog = dialog
        dialog.exec()
        self.update_dialog = None

    def build_banner_window(self):
        dialog = BannerAppearanceWindow(self)
        dialog.load_values(self.banner_settings)
        return dialog

    def open_banner_settings(self):
        self.banner_window.show()
        self.banner_window.raise_()
        self.banner_window.activateWindow()
        self.banner_settings_btn.setText("✕  BACKGROUND")

    def apply_saved_banner_settings(self):
        default_path = self.scene.default_image_path
        image_path = self.banner_settings.value("banner/image", default_path)
        if not image_path or not os.path.isfile(str(image_path)):
            image_path = default_path
        self.scene.set_image(str(image_path))

        self.scene.set_animation(str(self.banner_settings.value("banner/animation", "none")))
        self.scene.set_speed(int(self.banner_settings.value("banner/speed", 45)))
        self.scene.set_intensity(int(self.banner_settings.value("banner/intensity", 35)))
        self.scene.set_fit_mode(str(self.banner_settings.value("banner/fit_mode", "fill")))
        self.scene.set_scanlines(self.banner_settings.value("banner/scanlines", True, type=bool))

    def choose_banner_image(self):
        image_path, _ = QFileDialog.getOpenFileName(
            self,
            "Выбрать изображение для AFTERGLOW FM",
            "",
            "Images (*.png *.jpg *.jpeg *.webp *.bmp);;All files (*)",
        )
        if not image_path:
            return

        try:
            app_data = QStandardPaths.writableLocation(QStandardPaths.AppDataLocation)
            target_dir = Path(app_data) / "custom_banners"
            target_dir.mkdir(parents=True, exist_ok=True)

            extension = Path(image_path).suffix.lower()
            if extension not in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}:
                QMessageBox.warning(
                    self, "Формат не поддерживается",
                    "Выбери PNG, JPG, WEBP или BMP."
                )
                return

            target_path = target_dir / f"banner_{uuid.uuid4().hex}{extension}"
            shutil.copy2(image_path, target_path)

            if not self.scene.set_image(str(target_path)):
                raise RuntimeError("Не удалось прочитать выбранное изображение.")

            self.banner_settings.setValue("banner/image", str(target_path))
            if hasattr(self, "banner_window"):
                self.banner_window.refresh_preview()
            self.statusBar().showMessage("Фон обновлён и сохранён.", 3500)
        except Exception as exc:
            QMessageBox.warning(self, "Ошибка изображения", str(exc))

    def reset_banner_image(self):
        default_path = self.scene.default_image_path
        if self.scene.set_image(default_path):
            self.banner_settings.setValue("banner/image", default_path)
            self.banner_window.refresh_preview()
            self.statusBar().showMessage("Стандартный фон восстановлен.", 3000)

    def on_banner_options_changed(self, *args):
        if not hasattr(self, "banner_window"):
            return

        window = self.banner_window
        animation = str(window.animation_combo.currentData() or "none")
        fit_mode = str(window.fit_combo.currentData() or "fill")
        speed = window.speed_slider.value()
        intensity = window.intensity_slider.value()
        scanlines = window.scanlines_check.isChecked()

        self.scene.set_animation(animation)
        self.scene.set_fit_mode(fit_mode)
        self.scene.set_speed(speed)
        self.scene.set_intensity(intensity)
        self.scene.set_scanlines(scanlines)

        self.banner_settings.setValue("banner/animation", animation)
        self.banner_settings.setValue("banner/fit_mode", fit_mode)
        self.banner_settings.setValue("banner/speed", speed)
        self.banner_settings.setValue("banner/intensity", intensity)
        self.banner_settings.setValue("banner/scanlines", scanlines)

    def build_eq_window(self):
        dialog = EqualizerWindow(self)
        dialog.setStyleSheet(STYLESHEET)
        outer = QVBoxLayout(dialog)
        outer.setContentsMargins(12, 9, 12, 10)
        outer.setSpacing(6)

        title_row = QHBoxLayout()
        heading = QLabel("ANALOG EQ  /  FX")
        heading.setStyleSheet("color:#ffe0dc; font-size:12px; font-weight:900; letter-spacing:2px;")
        title_row.addWidget(heading)
        friction = QLabel("STIFF KNOBS  ·  7 PX / STEP")
        friction.setObjectName("eyebrow")
        title_row.addWidget(friction)
        title_row.addStretch()
        title_row.addWidget(QLabel("AFTERGLOW FM"))
        outer.addLayout(title_row)

        preset_row = QHBoxLayout()
        preset_label = QLabel("MY PRESETS")
        preset_label.setObjectName("eyebrow")
        preset_row.addWidget(preset_label)

        self.eq_preset = QComboBox()
        self.eq_preset.setMinimumWidth(190)
        self.eq_preset.setMaximumWidth(220)
        self.eq_preset.addItem("— SELECT SAVED PRESET —", None)
        self.eq_preset.currentIndexChanged.connect(self.load_selected_eq_preset)
        preset_row.addWidget(self.eq_preset)

        self.eq_save_btn = QPushButton("＋ SAVE")
        self.eq_save_btn.setObjectName("primary")
        self.eq_save_btn.clicked.connect(self.save_current_eq_preset)
        preset_row.addWidget(self.eq_save_btn)

        self.eq_delete_btn = QPushButton("DELETE")
        self.eq_delete_btn.clicked.connect(self.delete_selected_eq_preset)
        self.eq_delete_btn.setEnabled(False)
        preset_row.addWidget(self.eq_delete_btn)

        self.eq_reset_btn = QPushButton("RESET")
        self.eq_reset_btn.clicked.connect(self.reset_eq_settings)
        preset_row.addWidget(self.eq_reset_btn)

        preset_row.addStretch()
        self.eq_state = QLabel("CURRENT SETTINGS")
        self.eq_state.setObjectName("eyebrow")
        preset_row.addWidget(self.eq_state)
        outer.addLayout(preset_row)

        controls = QHBoxLayout()
        controls.setSpacing(10)

        eq_group = QFrame()
        eq_group.setObjectName("eqGroup")
        eq_layout = QVBoxLayout(eq_group)
        eq_layout.setContentsMargins(7, 5, 7, 4)
        eq_layout.setSpacing(1)
        eq_title = QLabel("FREQUENCY  /  ±12 dB")
        eq_title.setObjectName("eyebrow")
        eq_layout.addWidget(eq_title)
        eq_row = QHBoxLayout()
        eq_row.setSpacing(4)

        self.eq_knobs = []
        band_specs = [
            ("SUB", 60), ("LOW", 250), ("MID", 1000), ("PRES", 4000), ("AIR", 12000)
        ]
        for index, (label, frequency) in enumerate(band_specs):
            knob = StiffRotaryKnob(
                label, -12, 12, 0, step=1, suffix="dB", pixels_per_step=7
            )
            knob.valueChanged.connect(
                lambda value, band=index: self.player.set_eq_band(band, value)
            )
            knob.valueChanged.connect(self.mark_eq_custom)
            self.eq_knobs.append(knob)
            eq_row.addWidget(knob)
        eq_layout.addLayout(eq_row)
        controls.addWidget(eq_group, 5)

        fx_group = QFrame()
        fx_group.setObjectName("eqGroup")
        fx_layout = QVBoxLayout(fx_group)
        fx_layout.setContentsMargins(7, 5, 7, 4)
        fx_layout.setSpacing(1)
        fx_title = QLabel("ANALOG FX")
        fx_title.setObjectName("eyebrow")
        fx_layout.addWidget(fx_title)
        fx_row = QHBoxLayout()
        fx_row.setSpacing(4)

        self.fx_knobs = {}
        fx_specs = [
            ("SPACE", "space", 0, 100, 0, "%"),
            ("WARMTH", "warmth", 0, 100, 0, "%"),
            ("WIDTH", "width", 50, 150, 100, "%"),
        ]
        for label, key, minimum, maximum, initial, suffix in fx_specs:
            knob = StiffRotaryKnob(
                label, minimum, maximum, initial, step=5, suffix=suffix,
                pixels_per_step=7
            )
            knob.valueChanged.connect(
                lambda value, effect=key: self.player.set_effect(effect, value)
            )
            knob.valueChanged.connect(self.mark_eq_custom)
            self.fx_knobs[key] = knob
            fx_row.addWidget(knob)
        fx_layout.addLayout(fx_row)
        controls.addWidget(fx_group, 3)

        outer.addLayout(controls)
        return dialog

    def toggle_eq_panel(self):
        if self.eq_window.isVisible():
            self.eq_window.hide()
            self.eq_toggle_btn.setText("🎛  OPEN EQUALIZER")
            return

        # Center the compact floating window over the main app when first opened.
        center = self.frameGeometry().center()
        self.eq_window.move(center - self.eq_window.rect().center())
        self.eq_window.show()
        self.eq_window.raise_()
        self.eq_window.activateWindow()
        self.eq_toggle_btn.setText("✕  CLOSE EQUALIZER")


    def _current_eq_settings(self):
        return {
            "eq": [knob.value for knob in self.eq_knobs],
            "fx": {key: knob.value for key, knob in self.fx_knobs.items()},
        }

    def _set_eq_settings(self, eq_values, effects):
        self._loading_eq_preset = True
        try:
            for knob, value in zip(self.eq_knobs, eq_values):
                knob.setValue(value)
            for key, knob in self.fx_knobs.items():
                knob.setValue(effects.get(key, knob.value))
        finally:
            self._loading_eq_preset = False
        self.player.apply_preset(eq_values, effects)

    def mark_eq_custom(self, value):
        if getattr(self, "_loading_eq_preset", False):
            return
        self.eq_state.setText("UNSAVED CHANGES")
        self.eq_state.setStyleSheet("color:#ffaaa1; font-size:10px; letter-spacing:1px;")

    def refresh_eq_presets(self, select_name=None):
        current_name = select_name
        if current_name is None and hasattr(self, "eq_preset"):
            current_name = self.eq_preset.currentData()

        self.eq_preset.blockSignals(True)
        self.eq_preset.clear()
        self.eq_preset.addItem("— SELECT SAVED PRESET —", None)
        for row in self.db.eq_presets():
            self.eq_preset.addItem(row["name"], row["name"])

        selected_index = 0
        if current_name:
            for index in range(1, self.eq_preset.count()):
                if self.eq_preset.itemData(index) == current_name:
                    selected_index = index
                    break
        self.eq_preset.setCurrentIndex(selected_index)
        self.eq_preset.blockSignals(False)
        self.eq_delete_btn.setEnabled(selected_index > 0)

    def load_selected_eq_preset(self, index):
        if getattr(self, "_loading_eq_preset", False):
            return
        name = self.eq_preset.itemData(index)
        self.eq_delete_btn.setEnabled(bool(name))
        if not name:
            return

        preset = self.db.get_eq_preset(name)
        if preset is None:
            QMessageBox.warning(
                self, "Preset unavailable",
                "This saved preset could not be read from the local library."
            )
            return

        self._set_eq_settings(preset["eq"], preset["fx"])
        self.eq_state.setText("SAVED PRESET  ·  " + preset["name"].upper())
        self.eq_state.setStyleSheet("color:#9e819e; font-size:10px; letter-spacing:1px;")
        self.statusBar().showMessage(f"Loaded preset: {preset['name']}", 3000)

    def save_current_eq_preset(self):
        current_name = self.eq_preset.currentData() or ""
        name, accepted = QInputDialog.getText(
            self, "Save EQ preset", "Name this sound:",
            QLineEdit.Normal, current_name
        )
        if not accepted:
            return
        name = " ".join(name.strip().split())
        if not name:
            QMessageBox.information(self, "Name required", "Enter a name for your preset.")
            return

        existing = self.db.get_eq_preset(name)
        if existing is not None:
            answer = QMessageBox.question(
                self,
                "Replace saved preset?",
                f"A preset named “{name}” already exists. Replace its settings?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if answer != QMessageBox.Yes:
                return

        settings = self._current_eq_settings()
        try:
            saved_name = self.db.save_eq_preset(name, settings["eq"], settings["fx"])
        except (ValueError, TypeError) as exc:
            QMessageBox.warning(self, "Could not save preset", str(exc))
            return

        self.refresh_eq_presets(select_name=saved_name)
        self.eq_state.setText("SAVED  ·  " + saved_name.upper())
        self.eq_state.setStyleSheet("color:#ffaaa1; font-size:10px; letter-spacing:1px;")
        self.statusBar().showMessage(f"Saved EQ preset: {saved_name}", 3500)

    def delete_selected_eq_preset(self):
        name = self.eq_preset.currentData()
        if not name:
            return
        answer = QMessageBox.question(
            self,
            "Delete preset?",
            f"Delete “{name}” from your saved presets?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if answer != QMessageBox.Yes:
            return

        self.db.delete_eq_preset(name)
        self.refresh_eq_presets()
        self.eq_state.setText("PRESET DELETED  ·  CURRENT SOUND UNCHANGED")
        self.eq_state.setStyleSheet("color:#9e819e; font-size:10px; letter-spacing:1px;")
        self.statusBar().showMessage(f"Deleted preset: {name}", 3000)

    def reset_eq_settings(self):
        eq_values = [0, 0, 0, 0, 0]
        effects = {"space": 0, "warmth": 0, "width": 100}
        self._set_eq_settings(eq_values, effects)
        self.eq_preset.blockSignals(True)
        self.eq_preset.setCurrentIndex(0)
        self.eq_preset.blockSignals(False)
        self.eq_delete_btn.setEnabled(False)
        self.eq_state.setText("FLAT SETTINGS  ·  NOT SAVED")
        self.eq_state.setStyleSheet("color:#9e819e; font-size:10px; letter-spacing:1px;")


    def refresh_everything(self):
        self.all_tracks_cache = self.db.all_tracks()
        self.refresh_playlist_nav()
        self.refresh_eq_presets()
        self.refresh_view()

    def refresh_playlist_nav(self):
        current_id = self.current_view[1] if self.current_view[0] == "playlist" else None
        self.playlist_list.clear()
        for playlist in self.db.playlists():
            item = QListWidgetItem("▸  " + playlist["name"])
            item.setData(Qt.UserRole, playlist["id"])
            self.playlist_list.addItem(item)
            if playlist["id"] == current_id:
                self.playlist_list.setCurrentItem(item)

    def refresh_view(self):
        kind, identifier = self.current_view
        if kind == "favorites":
            tracks = self.db.favorites()
            self.page_title.setText("YOUR FAVORITES")
            self.page_subtitle.setText("THE TRACKS THAT STAY WITH YOU")
            self.library_caption.setText("FAVORITES")
        elif kind == "playlist":
            tracks = self.db.playlist_tracks(identifier)
            playlist = next((p for p in self.db.playlists() if p["id"] == identifier), None)
            name = playlist["name"] if playlist else "MIXTAPE"
            self.page_title.setText(name.upper())
            self.page_subtitle.setText("YOUR PERSONAL MIXTAPE")
            self.library_caption.setText("TRACKLIST")
        else:
            tracks = self.db.all_tracks()
            self.page_title.setText("YOUR SOUNDTRACK")
            self.page_subtitle.setText("A PERSONAL RADIO FOR AFTER DARK")
            self.library_caption.setText("THE LIBRARY")

        self.visible_tracks = tracks
        self.apply_filter(self.search.text())
        self.refresh_favorite_button()

    def apply_filter(self, query):
        q = query.casefold().strip()
        filtered = [
            t for t in self.visible_tracks
            if q in t[2].casefold() or q in t[3].casefold() or q in t[4].casefold()
        ]
        self.table.setRowCount(len(filtered))
        for row, track in enumerate(filtered):
            track_id, path, title, artist, album, duration, cover = track
            title_item = QTableWidgetItem("♫   " + title)
            title_item.setData(Qt.UserRole, track_id)
            title_item.setToolTip(path)
            self.table.setItem(row, 0, title_item)
            self.table.setItem(row, 1, QTableWidgetItem(artist))
            self.table.setItem(row, 2, QTableWidgetItem(album))
            self.table.setItem(row, 3, QTableWidgetItem(self.format_time(duration) if duration else "—"))
            self.table.setRowHeight(row, 39)
        self.track_count.setText(f"{len(filtered)} / {len(self.visible_tracks)} TRACKS")

    def show_library(self):
        self.current_view = ("library", None)
        self.refresh_view()

    def show_favorites(self):
        self.current_view = ("favorites", None)
        self.refresh_view()

    def on_playlist_clicked(self, item):
        self.current_view = ("playlist", item.data(Qt.UserRole))
        self.refresh_view()

    def create_playlist(self):
        name, ok = QInputDialog.getText(self, "New mixtape", "Give your mixtape a name:")
        if not ok or not name.strip():
            return
        playlist_id = self.db.create_playlist(name)
        if playlist_id is None:
            QMessageBox.information(self, "Mixtape exists", "A mixtape with that name already exists.")
            return
        self.current_view = ("playlist", playlist_id)
        self.refresh_playlist_nav()
        self.refresh_view()

    def import_tracks(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Import your music", "", AUDIO_FILTER)
        if not paths:
            return
        added = 0
        for path in paths:
            before = len(self.db.all_tracks())
            self.db.add_track(read_metadata(path))
            after = len(self.db.all_tracks())
            added += max(0, after - before)
        self.all_tracks_cache = self.db.all_tracks()
        self.refresh_playlist_nav()
        self.refresh_view()
        self.statusBar().showMessage(f"Added {added} new track(s) to your local library", 4500)

    def selected_track_id(self):
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        return item.data(Qt.UserRole) if item else None

    def play_table_row(self, row, column):
        item = self.table.item(row, 0)
        if item:
            self.play_track(item.data(Qt.UserRole))

    def play_track(self, track_id):
        self.auto_advance_timer.stop()
        self._auto_advance_pending = False
        track = self.db.get_track(track_id)
        if not track:
            return
        _, path, title, artist, album, duration, cover = track
        if not Path(path).exists():
            QMessageBox.warning(self, "File not found", f"This audio file is missing:\n{path}")
            return
        self.current_track_id = track_id
        self.visualizer.reset_spectrum()
        try:
            self.player.load(path)
            self.player.play()
        except Exception as exc:
            QMessageBox.warning(self, "Audio playback", str(exc))
            return
        self.now_title.setText(title)
        self.now_artist.setText(artist)
        self.now_album.setText(album.upper())
        self.set_cover(cover)
        self.refresh_favorite_button()
        self.statusBar().showMessage(f"NOW PLAYING  ·  {title}", 3000)

    def set_cover(self, cover_path):
        if cover_path and Path(cover_path).exists():
            pixmap = QPixmap(cover_path)
            if not pixmap.isNull():
                self.art.setPixmap(
                    pixmap.scaled(58, 58, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
                )
                self.art.setText("")
                return
        self.art.setPixmap(QPixmap())
        self.art.setText("♫")

    def toggle_play(self):
        if self.player.is_playing:
            self.player.pause()
        elif self.player.has_track:
            # If the user restarts the just-finished track during the small
            # hand-off window, cancel the pending automatic next-track action.
            self.auto_advance_timer.stop()
            self._auto_advance_pending = False
            self.player.play()
        elif self.visible_tracks:
            self.play_track(self.visible_tracks[0][0])
        else:
            self.statusBar().showMessage("Import some tracks to start listening.", 3500)

    def update_play_button(self, playing):
        playing = bool(playing)
        self.play_btn.setText("Ⅱ" if playing else "▶")
        self.visualizer.set_playing(playing)

    def _playback_list(self):
        tracks = self.visible_tracks
        if not tracks and self.current_view[0] != "library":
            tracks = self.db.all_tracks()
        return tracks

    def next_track(self, automatic=False):
        tracks = self._playback_list()
        ids = [track[0] for track in tracks]
        next_id = choose_next_track(
            ids,
            self.current_track_id,
            shuffle=self.shuffle,
            repeat_mode=self.repeat_mode,
            automatic=automatic,
        )
        if next_id is None:
            self.player.stop()
            return
        self.play_track(next_id)

    def previous_track(self):
        if self.player.position() > 3500:
            self.player.setPosition(0)
            return
        tracks = self._playback_list()
        ids = [track[0] for track in tracks]
        if self.current_track_id in ids and ids:
            index = ids.index(self.current_track_id)
            self.play_track(ids[(index - 1) % len(ids)])

    def schedule_track_advance(self):
        # Do not load the next file from inside QAudioSink.stateChanged.
        # Let the output callback return first, then switch the decoder/sink.
        if self._auto_advance_pending:
            return
        self._auto_advance_pending = True
        self.auto_advance_timer.start(140)

    def on_track_finished(self):
        self._auto_advance_pending = False
        self.next_track(automatic=True)

    def toggle_current_favorite(self):
        if self.current_track_id is None:
            return
        self.db.toggle_favorite(self.current_track_id)
        self.refresh_favorite_button()
        if self.current_view[0] == "favorites":
            self.refresh_view()

    def refresh_favorite_button(self):
        active = self.current_track_id is not None and self.db.is_favorite(self.current_track_id)
        self.favorite_btn.setText("♥" if active else "♡")
        self.favorite_btn.setProperty("active", active)
        self.favorite_btn.style().unpolish(self.favorite_btn)
        self.favorite_btn.style().polish(self.favorite_btn)

    def add_selected_to_playlist(self):
        track_id = self.selected_track_id()
        if track_id is None:
            QMessageBox.information(self, "Select a track", "Choose a track in the list first.")
            return
        playlists = self.db.playlists()
        if not playlists:
            answer = QMessageBox.question(
                self, "Create a mixtape?", "You don't have any mixtapes yet. Create one now?"
            )
            if answer == QMessageBox.Yes:
                self.create_playlist()
            return
        names = [p["name"] for p in playlists]
        name, ok = QInputDialog.getItem(self, "Add to mixtape", "Choose a mixtape:", names, 0, False)
        if ok and name:
            playlist = next(p for p in playlists if p["name"] == name)
            self.db.add_to_playlist(playlist["id"], track_id)
            self.statusBar().showMessage(f"Added to {name}", 3000)

    def remove_selected(self):
        track_id = self.selected_track_id()
        if track_id is None:
            return
        if self.current_view[0] == "playlist":
            self.db.remove_from_playlist(self.current_view[1], track_id)
        else:
            answer = QMessageBox.question(
                self, "Remove track", "Remove this track from your library? The original audio file will NOT be deleted."
            )
            if answer != QMessageBox.Yes:
                return
            self.db.remove_track(track_id)
            if self.current_track_id == track_id:
                self.player.stop()
                self.current_track_id = None
                self.now_title.setText("Nothing playing")
                self.now_artist.setText("Choose a track from your library")
                self.now_album.setText("AFTERGLOW FM")
                self.set_cover("")
        self.refresh_everything()

    def table_context_menu(self, pos):
        row = self.table.rowAt(pos.y())
        if row < 0:
            return
        item = self.table.item(row, 0)
        track_id = item.data(Qt.UserRole)
        menu = QMenu(self)
        play_action = menu.addAction("Play track")
        fav_action = menu.addAction("Remove from favorites" if self.db.is_favorite(track_id) else "Add to favorites")
        menu.addSeparator()
        add_action = menu.addAction("Add to mixtape…")
        remove_action = menu.addAction("Remove from this mixtape" if self.current_view[0] == "playlist" else "Remove from library")
        chosen = menu.exec(self.table.viewport().mapToGlobal(pos))
        if chosen == play_action:
            self.play_track(track_id)
        elif chosen == fav_action:
            self.db.toggle_favorite(track_id)
            self.refresh_view()
            self.refresh_favorite_button()
        elif chosen == add_action:
            self.table.setCurrentCell(row, 0)
            self.add_selected_to_playlist()
        elif chosen == remove_action:
            self.table.setCurrentCell(row, 0)
            self.remove_selected()

    def toggle_shuffle(self):
        self.shuffle = not self.shuffle
        self.set_mode_button(self.shuffle_btn, self.shuffle)

    def toggle_repeat(self):
        modes = ("off", "all", "one")
        current_index = modes.index(self.repeat_mode)
        self.repeat_mode = modes[(current_index + 1) % len(modes)]

        labels = {
            "off": "↻",
            "all": "↻∞",
            "one": "↻¹",
        }
        tooltips = {
            "off": "Repeat off",
            "all": "Repeat all tracks",
            "one": "Repeat current track",
        }
        self.repeat_btn.setText(labels[self.repeat_mode])
        self.repeat_btn.setToolTip(tooltips[self.repeat_mode])
        self.set_mode_button(self.repeat_btn, self.repeat_mode != "off")

    @staticmethod
    def set_mode_button(button, active):
        button.setProperty("active", active)
        button.style().unpolish(button)
        button.style().polish(button)


    def start_seek(self):
        self.is_seeking = True

    def finish_seek(self):
        self.player.setPosition(self.seek.value())
        self.is_seeking = False

    def update_position(self, position):
        if not self.is_seeking:
            self.seek.setValue(position)
        self.elapsed.setText(self.format_time(position))

    def update_duration(self, duration):
        self.seek.setRange(0, max(0, duration))
        self.total.setText(self.format_time(duration))

    @staticmethod
    def format_time(milliseconds):
        seconds = max(0, milliseconds // 1000)
        return f"{seconds // 60}:{seconds % 60:02d}"

    def show_player_error(self, error_message):
        self.statusBar().showMessage("Playback issue: " + str(error_message), 9000)

    def closeEvent(self, event):
        update_dialog = getattr(self, "update_dialog", None)
        if update_dialog is not None and update_dialog.is_busy:
            QMessageBox.information(
                self,
                "Update in progress",
                "Дождись завершения проверки или загрузки обновления, затем закрой приложение.",
            )
            event.ignore()
            return

        if hasattr(self, "eq_window"):
            self.eq_window.close()
        if hasattr(self, "banner_window"):
            self.banner_window.close()
        if update_dialog is not None:
            update_dialog.close()
        if hasattr(self, "auto_advance_timer"):
            self.auto_advance_timer.stop()
        self.player.close()
        self.visualizer.reset_spectrum()
        self.db.close()
        event.accept()
