import random
import os
import shutil
import uuid
from pathlib import Path

from PySide6.QtCore import Qt, QSettings, QStandardPaths, QTimer
from PySide6.QtGui import QPixmap, QAction, QIcon, QColor, QBrush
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
QMainWindow, QWidget#root { background: #0a0811; color: #eee5ef; }
QFrame#sidebar { background: #100d18; border-right: 1px solid #2d2035; }
QFrame#topbar { background: #15111f; border: 1px solid #392744; border-radius: 14px; }
QFrame#player { background: #100c18; border-top: 1px solid #603252; }
QFrame#nowPlaying { background: #15111f; border: 1px solid #392744; border-radius: 17px; }
QFrame#eqGroup { background: #120e19; border: 1px solid #302337; border-radius: 12px; }
QDialog#eqWindow { background: #18121f; color: #eee5ef; border: 1px solid #443048; }
QDialog#bannerWindow { background: #15101c; color: #eee5ef; border: 1px solid #443048; }
QLabel#brandLogo { background: transparent; }
QLabel#settingsHint { color:#9c829f; font-size:10px; }
QLabel#eyebrow { color: #9c829f; font-size: 10px; font-weight: 700; letter-spacing: 1.5px; }
QLabel#section { color: #f3edf5; font-size: 27px; font-weight: 800; }
QLabel#muted { color: #9b8aa3; }
QLabel#panelTitle { color: #f4edf5; font-size: 21px; font-weight: 800; }
QLabel#panelArtist { color: #a998b0; font-size: 12px; }
QLabel#trackInfo { color: #e8deeb; font-size: 13px; font-weight: 700; }
QLabel#trackArtist { color: #a997b1; font-size: 11px; }
QLabel#cover { background: #211629; border: 1px solid #503553; border-radius: 12px; }
QCheckBox { color:#bda9bd; spacing:8px; }
QCheckBox::indicator { width:15px; height:15px; border:1px solid #60435f; border-radius:4px; background:#17111f; }
QCheckBox::indicator:checked { background:#e66bac; border-color:#f38bc2; }
QComboBox { background:#100d17; color:#ffe7f1; border:1px solid #402d48; border-radius:8px; padding:7px 10px; min-width:140px; }
QComboBox QAbstractItemView { background:#201827; color:#eee5ef; selection-background-color:#4a294c; }
QPushButton {
  background: #21192a; color: #e9ddeb; border: 1px solid #392744;
  border-radius: 10px; padding: 8px 11px; font-weight: 650;
}
QPushButton:hover { background: #35213b; border-color: #db6ab1; }
QPushButton:disabled { color: #706474; background: #201b27; }
QPushButton#primary { background: #e66bac; color: #251326; border: none; }
QPushButton#primary:hover { background: #f18bc1; }
QPushButton#navButton {
  text-align: left; background: transparent; border: 1px solid transparent;
  color: #d3c5d9; padding: 10px 12px; border-radius: 10px; font-size: 13px;
}
QPushButton#navButton:hover { background: #23182c; border-color: #47304c; }
QPushButton#navButton[active="true"] {
  background: #39213f; color: #ffd5ed; border-color: #6a3a68;
}
QPushButton#transport { border: none; background: transparent; border-radius: 21px; min-width: 39px; min-height: 39px; padding: 3px; font-size: 17px; }
QPushButton#transport:hover { background: #2b1d34; color: #f28ac1; }
QPushButton#play { background: #e66bac; color: #251326; border: 2px solid #f58bc1; border-radius: 28px; min-width: 54px; min-height: 54px; font-size: 19px; padding: 0; }
QPushButton#play:hover { background: #f18bc1; }
QPushButton#panelPlay { background: #291b34; color: #f7a1d0; border: 2px solid #e66bac; border-radius: 25px; min-width: 48px; min-height: 48px; font-size: 17px; padding: 0; }
QPushButton#panelPlay:hover { background: #472447; }
QPushButton#mode { padding: 7px 9px; color: #9e819e; border-color: transparent; background: transparent; }
QPushButton#mode[active="true"] { color: #f28ac1; border-color: #9b4e83; background: #28182e; }
QPushButton#heart { background: transparent; border: none; color: #b7a5c1; font-size: 19px; padding: 3px; }
QPushButton#heart:hover { color: #f28ac1; }
QPushButton#heart[active="true"] { color: #f078b7; }
QLineEdit { background: #100d17; color: #eee5ef; border: 1px solid #392b43; border-radius: 11px; padding: 11px 14px; }
QListWidget { background: transparent; border: none; color: #b7a4be; outline: 0; }
QListWidget::item { padding: 8px 9px; border-radius: 8px; }
QListWidget::item:selected { background: #39213f; color: #ffc9e6; }
QTableWidget {
  background: #100d18; alternate-background-color: #15111e; border: none;
  gridline-color: transparent; color: #e1d7e5; selection-background-color: #39213f;
  selection-color: #fff3fa; outline: 0;
}
QTableWidget::item { border-bottom: 1px solid #251c2d; padding: 8px 6px; }
QTableWidget::item:selected { background: #3a2342; }
QHeaderView::section {
  background: #100d18; color: #9a84a1; border: none; border-bottom: 1px solid #302337;
  padding: 10px 8px; font-size: 10px; font-weight: 800; letter-spacing: 1px;
}
QSlider::groove:horizontal { height: 5px; background: #42334d; border-radius: 3px; }
QSlider::sub-page:horizontal { background: #e66bac; border-radius: 3px; }
QSlider::handle:horizontal { background: #ffb1d7; border: 1px solid #ef88bc; width: 13px; height: 13px; margin: -5px 0; border-radius: 7px; }
QMenu { background:#201827; color:#e9ddeb; border:1px solid #402d48; }
QMenu::item:selected { background:#39213f; }
QScrollBar:vertical { background: #100d18; width: 8px; margin: 0; border-radius: 4px; }
QScrollBar::handle:vertical { background: #51405b; min-height: 24px; border-radius: 4px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QStatusBar { background: #100d18; color: #a58ca8; border-top: 1px solid #251c2d; }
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
        self.setWindowTitle("AFTERGLOW · СТУДИЯ ОФОРМЛЕНИЯ")
        self.setModal(False)
        self.setFixedSize(470, 475)
        self.setStyleSheet(STYLESHEET)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 13, 16, 13)
        outer.setSpacing(10)

        title = QLabel("СТУДИЯ ОФОРМЛЕНИЯ")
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
            self.owner.banner_settings_btn.setText("⚙   НАСТРОЙКИ")
        event.accept()


class EqualizerWindow(QDialog):
    """Compact floating EQ/FX window. Closing it hides it without resetting audio settings."""
    def __init__(self, parent=None):
        super().__init__(parent, Qt.Window)
        self.setObjectName("eqWindow")
        self.setWindowTitle("AFTERGLOW · ANALOG EQ + FX")
        self.setModal(False)
        self.setFixedSize(750, 275)

    def closeEvent(self, event):
        owner = self.parent()
        if owner is not None and hasattr(owner, "eq_toggle_btn"):
            owner.eq_toggle_btn.setText("≋   ЭКВАЛАЙЗЕР")
        event.accept()




class AfterglowWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"AFTERGLOW — Музыкальный плеер · v{APP_VERSION}")
        self.resize(1420, 900)
        self.setMinimumSize(1080, 720)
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
        self.statusBar().showMessage("AFTERGLOW ГОТОВ · ВЫБЕРИ СВОЙ ТРЕК", 5000)

    def build_ui(self):
        self.setStyleSheet(STYLESHEET)
        icon_path = Path(__file__).resolve().parent / "assets" / "afterglow.ico"
        if icon_path.is_file():
            self.setWindowIcon(QIcon(str(icon_path)))

        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)
        outer.addLayout(body, 1)

        # Left navigation / brand rail.
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(238)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(14, 17, 14, 13)
        side.setSpacing(4)

        brand_logo = QLabel()
        brand_logo.setObjectName("brandLogo")
        brand_logo.setAlignment(Qt.AlignCenter)
        logo_path = Path(__file__).resolve().parent / "assets" / "afterglow_logo.png"
        if logo_path.is_file():
            brand_logo.setPixmap(
                QPixmap(str(logo_path)).scaled(
                    210, 135, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
            )
        else:
            brand_logo.setText("AFTERGLOW")
        brand_logo.setFixedHeight(125)
        side.addWidget(brand_logo)
        side.addSpacing(3)

        nav_label = QLabel("ТВОЯ МУЗЫКА")
        nav_label.setObjectName("eyebrow")
        side.addWidget(nav_label)

        def make_nav_button(text, callback):
            button = QPushButton(text)
            button.setObjectName("navButton")
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(callback)
            side.addWidget(button)
            return button

        self.nav_library = make_nav_button("♫   Моя музыка", self.show_library)
        self.nav_playlists = make_nav_button("☷   Плейлисты", self.show_playlists)
        self.nav_favorites = make_nav_button("♡   Избранное", self.show_favorites)
        self.nav_artists = make_nav_button("♬   Исполнители", self.show_artists)
        self.nav_albums = make_nav_button("◉   Альбомы", self.show_albums)

        divider = QFrame()
        divider.setFrameShape(QFrame.HLine)
        divider.setStyleSheet("color:#302337; background:#302337; max-height:1px;")
        side.addWidget(divider)
        side.addSpacing(2)

        self.eq_toggle_btn = make_nav_button("≋   Эквалайзер", self.toggle_eq_panel)
        self.banner_settings_btn = make_nav_button("⚙   Настройки", self.open_banner_settings)
        self.update_button = make_nav_button("↻   Обновления", self.open_update_center)
        self.update_button.setToolTip("Проверить наличие новой версии AFTERGLOW")

        playlist_head = QHBoxLayout()
        playlist_label = QLabel("МОИ ПЛЕЙЛИСТЫ")
        playlist_label.setObjectName("eyebrow")
        playlist_head.addWidget(playlist_label)
        playlist_head.addStretch()
        add_playlist = QPushButton("+")
        add_playlist.setFixedSize(27, 27)
        add_playlist.setToolTip("Создать плейлист")
        add_playlist.clicked.connect(self.create_playlist)
        playlist_head.addWidget(add_playlist)
        side.addLayout(playlist_head)

        self.playlist_list = QListWidget()
        self.playlist_list.setMaximumHeight(90)
        self.playlist_list.itemClicked.connect(self.on_playlist_clicked)
        side.addWidget(self.playlist_list)

        side.addStretch(1)

        # Keep the animated city artwork as a compact footer in the sidebar.
        self.scene = SunsetScene()
        self.scene.setMinimumHeight(0)
        self.scene.setFixedHeight(95)
        side.addWidget(self.scene)
        body.addWidget(sidebar)

        # Main area: library table plus a dedicated now-playing card.
        content = QWidget()
        content_row = QHBoxLayout(content)
        content_row.setContentsMargins(20, 17, 18, 14)
        content_row.setSpacing(16)
        body.addWidget(content, 1)

        center = QWidget()
        main = QVBoxLayout(center)
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(14)
        content_row.addWidget(center, 1)

        top = QFrame()
        top.setObjectName("topbar")
        top_layout = QHBoxLayout(top)
        top_layout.setContentsMargins(13, 8, 13, 8)
        self.search = QLineEdit()
        self.search.setPlaceholderText("⌕   Поиск по музыке...")
        self.search.textChanged.connect(self.apply_filter)
        top_layout.addWidget(self.search, 1)
        self.clock = QLabel("AFTER HOURS")
        self.clock.setObjectName("eyebrow")
        top_layout.addWidget(self.clock)
        main.addWidget(top)

        page_head = QHBoxLayout()
        page_titles = QVBoxLayout()
        self.page_title = QLabel("Моя музыка")
        self.page_title.setObjectName("section")
        self.page_subtitle = QLabel("ТВОЯ КОЛЛЕКЦИЯ ДЛЯ ПОЗДНИХ ЧАСОВ")
        self.page_subtitle.setObjectName("eyebrow")
        page_titles.addWidget(self.page_title)
        page_titles.addWidget(self.page_subtitle)
        page_head.addLayout(page_titles)
        page_head.addStretch()
        self.import_btn = QPushButton("＋  ИМПОРТИРОВАТЬ")
        self.import_btn.setObjectName("primary")
        self.import_btn.clicked.connect(self.import_tracks)
        page_head.addWidget(self.import_btn, alignment=Qt.AlignVCenter)
        main.addLayout(page_head)

        tools_row = QHBoxLayout()
        self.library_caption = QLabel("МОЯ КОЛЛЕКЦИЯ")
        self.library_caption.setStyleSheet(
            "font-size:13px; font-weight:800; color:#e5d7e8; letter-spacing:1px;"
        )
        tools_row.addWidget(self.library_caption)
        self.track_count = QLabel("0 ТРЕКОВ")
        self.track_count.setObjectName("eyebrow")
        tools_row.addWidget(self.track_count)
        tools_row.addStretch()
        self.add_to_playlist_btn = QPushButton("＋  В ПЛЕЙЛИСТ")
        self.add_to_playlist_btn.clicked.connect(self.add_selected_to_playlist)
        tools_row.addWidget(self.add_to_playlist_btn)
        self.remove_btn = QPushButton("УДАЛИТЬ")
        self.remove_btn.clicked.connect(self.remove_selected)
        tools_row.addWidget(self.remove_btn)
        main.addLayout(tools_row)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["#", "НАЗВАНИЕ", "ИСПОЛНИТЕЛЬ", "АЛЬБОМ", "ВРЕМЯ", "♡"]
        )
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Fixed)
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        header.setSectionResizeMode(3, QHeaderView.Stretch)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.Fixed)
        self.table.setColumnWidth(0, 36)
        self.table.setColumnWidth(5, 38)
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.setFocusPolicy(Qt.NoFocus)
        self.table.cellDoubleClicked.connect(self.play_table_row)
        self.table.cellClicked.connect(self.on_table_cell_clicked)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.table_context_menu)
        main.addWidget(self.table, 1)

        # Now-playing panel at the right, matching the visual reference.
        player_panel = QFrame()
        player_panel.setObjectName("nowPlaying")
        player_panel.setFixedWidth(326)
        panel = QVBoxLayout(player_panel)
        panel.setContentsMargins(17, 16, 17, 15)
        panel.setSpacing(10)

        panel_heading = QLabel("СЕЙЧАС ИГРАЕТ")
        panel_heading.setObjectName("eyebrow")
        panel.addWidget(panel_heading)

        self.panel_cover = QLabel()
        self.panel_cover.setObjectName("cover")
        self.panel_cover.setAlignment(Qt.AlignCenter)
        self.panel_cover.setFixedSize(290, 252)
        self.panel_cover.setScaledContents(False)
        panel.addWidget(self.panel_cover, alignment=Qt.AlignHCenter)

        panel_meta = QHBoxLayout()
        panel_text = QVBoxLayout()
        self.panel_title = QLabel("Ничего не играет")
        self.panel_title.setObjectName("panelTitle")
        self.panel_title.setWordWrap(True)
        self.panel_artist = QLabel("Выбери трек из своей библиотеки")
        self.panel_artist.setObjectName("panelArtist")
        self.panel_artist.setWordWrap(True)
        panel_text.addWidget(self.panel_title)
        panel_text.addWidget(self.panel_artist)
        panel_meta.addLayout(panel_text, 1)

        self.panel_favorite_btn = QPushButton("♡")
        self.panel_favorite_btn.setObjectName("heart")
        self.panel_favorite_btn.setToolTip("Добавить в избранное")
        self.panel_favorite_btn.clicked.connect(self.toggle_current_favorite)
        panel_meta.addWidget(self.panel_favorite_btn, alignment=Qt.AlignTop)
        panel.addLayout(panel_meta)

        times = QHBoxLayout()
        self.elapsed = QLabel("0:00")
        self.elapsed.setObjectName("eyebrow")
        self.total = QLabel("0:00")
        self.total.setObjectName("eyebrow")
        times.addWidget(self.elapsed)
        times.addStretch()
        times.addWidget(self.total)
        panel.addLayout(times)

        self.seek = QSlider(Qt.Horizontal)
        self.seek.setRange(0, 0)
        self.seek.sliderPressed.connect(self.start_seek)
        self.seek.sliderReleased.connect(self.finish_seek)
        panel.addWidget(self.seek)

        panel_controls = QHBoxLayout()
        panel_controls.addStretch()
        self.panel_prev_btn = QPushButton("◀|")
        self.panel_prev_btn.setObjectName("transport")
        self.panel_prev_btn.clicked.connect(self.previous_track)
        panel_controls.addWidget(self.panel_prev_btn)
        self.panel_play_btn = QPushButton("▶")
        self.panel_play_btn.setObjectName("panelPlay")
        self.panel_play_btn.clicked.connect(self.toggle_play)
        panel_controls.addWidget(self.panel_play_btn)
        self.panel_next_btn = QPushButton("|▶")
        self.panel_next_btn.setObjectName("transport")
        self.panel_next_btn.clicked.connect(self.next_track)
        panel_controls.addWidget(self.panel_next_btn)
        panel_controls.addStretch()
        panel.addLayout(panel_controls)
        panel.addStretch(1)
        content_row.addWidget(player_panel)

        self.banner_settings = QSettings("AFTERGLOW", "AFTERGLOW")
        self.apply_saved_banner_settings()
        self.banner_window = self.build_banner_window()
        self.eq_window = self.build_eq_window()

        # Persistent bottom transport bar across the full app width.
        playerbar = QFrame()
        playerbar.setObjectName("player")
        playerbar.setFixedHeight(86)
        p = QHBoxLayout(playerbar)
        p.setContentsMargins(18, 10, 20, 10)
        p.setSpacing(11)

        self.art = QLabel()
        self.art.setAlignment(Qt.AlignCenter)
        self.art.setFixedSize(58, 58)
        self.art.setObjectName("cover")
        p.addWidget(self.art)

        info = QVBoxLayout()
        self.now_title = QLabel("Ничего не воспроизводится")
        self.now_title.setObjectName("trackInfo")
        self.now_artist = QLabel("Выбери трек из библиотеки")
        self.now_artist.setObjectName("trackArtist")
        self.now_album = QLabel("AFTERGLOW")
        self.now_album.setObjectName("eyebrow")
        info.addWidget(self.now_title)
        info.addWidget(self.now_artist)
        info.addWidget(self.now_album)
        info.setSpacing(1)
        p.addLayout(info, 2)

        self.favorite_btn = QPushButton("♡")
        self.favorite_btn.setObjectName("heart")
        self.favorite_btn.setToolTip("Добавить в избранное")
        self.favorite_btn.clicked.connect(self.toggle_current_favorite)
        p.addWidget(self.favorite_btn)

        p.addStretch(1)
        self.visualizer = VhsVisualizer()
        self.visualizer.setFixedSize(116, 42)
        self.visualizer.setToolTip("Живой спектр — реагирует на музыку")
        p.addWidget(self.visualizer)

        self.shuffle_btn = QPushButton("⤨")
        self.shuffle_btn.setObjectName("mode")
        self.shuffle_btn.clicked.connect(self.toggle_shuffle)
        self.shuffle_btn.setToolTip("Случайный порядок")
        p.addWidget(self.shuffle_btn)

        self.prev_btn = QPushButton("◀|")
        self.prev_btn.setObjectName("transport")
        self.prev_btn.clicked.connect(self.previous_track)
        p.addWidget(self.prev_btn)

        self.play_btn = QPushButton("▶")
        self.play_btn.setObjectName("play")
        self.play_btn.clicked.connect(self.toggle_play)
        p.addWidget(self.play_btn)

        self.next_btn = QPushButton("|▶")
        self.next_btn.setObjectName("transport")
        self.next_btn.clicked.connect(self.next_track)
        p.addWidget(self.next_btn)

        self.repeat_btn = QPushButton("↻")
        self.repeat_btn.setObjectName("mode")
        self.repeat_btn.clicked.connect(self.toggle_repeat)
        self.repeat_btn.setToolTip("Повтор выключен")
        p.addWidget(self.repeat_btn)

        volume_label = QLabel("◖")
        volume_label.setStyleSheet("color:#cdb4d3; font-size:18px;")
        p.addWidget(volume_label)
        self.volume = QSlider(Qt.Horizontal)
        self.volume.setFixedWidth(105)
        self.volume.setRange(0, 100)
        self.volume.setValue(72)
        self.volume.valueChanged.connect(
            lambda value: self.player.set_volume(value / 100)
        )
        p.addWidget(self.volume)

        outer.addWidget(playerbar)
        self.set_nav_state()
        self.set_cover("")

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
        self.banner_settings_btn.setText("✕   НАСТРОЙКИ")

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
            "Выбрать изображение для AFTERGLOW",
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
        title_row.addWidget(QLabel("AFTERGLOW"))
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
            self.eq_toggle_btn.setText("≋   ЭКВАЛАЙЗЕР")
            return

        # Center the compact floating window over the main app when first opened.
        center = self.frameGeometry().center()
        self.eq_window.move(center - self.eq_window.rect().center())
        self.eq_window.show()
        self.eq_window.raise_()
        self.eq_window.activateWindow()
        self.eq_toggle_btn.setText("✕   ЗАКРЫТЬ EQ")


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
        all_tracks = self.db.all_tracks()

        if kind == "favorites":
            tracks = self.db.favorites()
            self.page_title.setText("Избранное")
            self.page_subtitle.setText("ТВОИ ЛЮБИМЫЕ ТРЕКИ")
            self.library_caption.setText("ИЗБРАННОЕ")
        elif kind == "playlist":
            tracks = self.db.playlist_tracks(identifier)
            playlist = next((p for p in self.db.playlists() if p["id"] == identifier), None)
            name = playlist["name"] if playlist else "ПЛЕЙЛИСТ"
            self.page_title.setText(name)
            self.page_subtitle.setText("ТВОЯ ПЕРСОНАЛЬНАЯ ПОДБОРКА")
            self.library_caption.setText("ТРЕК-ЛИСТ")
        elif kind == "artists":
            tracks = sorted(all_tracks, key=lambda track: (track[3].casefold(), track[2].casefold()))
            self.page_title.setText("Исполнители")
            self.page_subtitle.setText("МУЗЫКА, СГРУППИРОВАННАЯ ПО ИСПОЛНИТЕЛЯМ")
            self.library_caption.setText(f"ИСПОЛНИТЕЛИ · {len({t[3] for t in all_tracks})}")
        elif kind == "albums":
            tracks = sorted(all_tracks, key=lambda track: (track[4].casefold(), track[3].casefold()))
            self.page_title.setText("Альбомы")
            self.page_subtitle.setText("МУЗЫКА, СГРУППИРОВАННАЯ ПО АЛЬБОМАМ")
            self.library_caption.setText(f"АЛЬБОМЫ · {len({t[4] for t in all_tracks})}")
        else:
            tracks = all_tracks
            self.page_title.setText("Моя музыка")
            self.page_subtitle.setText("ТВОЯ КОЛЛЕКЦИЯ ДЛЯ ПОЗДНИХ ЧАСОВ")
            self.library_caption.setText("МОЯ КОЛЛЕКЦИЯ")

        self.visible_tracks = tracks
        self.apply_filter(self.search.text())
        self.refresh_favorite_button()
        self.set_nav_state()

    def apply_filter(self, query):
        q = query.casefold().strip()
        filtered = [
            track for track in self.visible_tracks
            if q in str(track[2]).casefold()
            or q in str(track[3]).casefold()
            or q in str(track[4]).casefold()
        ]
        self.table.setRowCount(len(filtered))
        for row, track in enumerate(filtered):
            track_id, path, title, artist, album, duration, cover = track

            number_item = QTableWidgetItem(str(row + 1))
            number_item.setTextAlignment(Qt.AlignCenter)
            number_item.setForeground(QBrush(QColor("#9a86a1")))
            self.table.setItem(row, 0, number_item)

            title_item = QTableWidgetItem(title)
            title_item.setData(Qt.UserRole, track_id)
            title_item.setToolTip(path)
            self.table.setItem(row, 1, title_item)
            self.table.setItem(row, 2, QTableWidgetItem(artist))
            self.table.setItem(row, 3, QTableWidgetItem(album))

            duration_item = QTableWidgetItem(
                self.format_time(duration) if duration else "—"
            )
            duration_item.setTextAlignment(Qt.AlignCenter)
            self.table.setItem(row, 4, duration_item)

            liked = self.db.is_favorite(track_id)
            favorite_item = QTableWidgetItem("♥" if liked else "♡")
            favorite_item.setTextAlignment(Qt.AlignCenter)
            favorite_item.setForeground(QBrush(QColor("#f078b7" if liked else "#9a86a1")))
            favorite_item.setToolTip("Убрать из избранного" if liked else "В избранное")
            favorite_item.setData(Qt.UserRole, track_id)
            self.table.setItem(row, 5, favorite_item)
            self.table.setRowHeight(row, 43)

        self.track_count.setText(f"{len(filtered)} / {len(self.visible_tracks)} ТРЕКОВ")

    def set_nav_state(self):
        active_kind = self.current_view[0]
        active_playlist = active_kind == "playlist"
        mapping = {
            self.nav_library: active_kind == "library",
            self.nav_playlists: active_playlist,
            self.nav_favorites: active_kind == "favorites",
            self.nav_artists: active_kind == "artists",
            self.nav_albums: active_kind == "albums",
        }
        for button, active in mapping.items():
            button.setProperty("active", active)
            button.style().unpolish(button)
            button.style().polish(button)

    def show_library(self):
        self.current_view = ("library", None)
        self.refresh_view()

    def show_playlists(self):
        playlists = self.db.playlists()
        if playlists:
            self.current_view = ("playlist", playlists[0]["id"])
            self.refresh_playlist_nav()
            self.refresh_view()
        else:
            self.create_playlist()

    def show_favorites(self):
        self.current_view = ("favorites", None)
        self.refresh_view()

    def show_artists(self):
        self.current_view = ("artists", None)
        self.refresh_view()

    def show_albums(self):
        self.current_view = ("albums", None)
        self.refresh_view()

    def on_playlist_clicked(self, item):
        self.current_view = ("playlist", item.data(Qt.UserRole))
        self.refresh_view()

    def on_table_cell_clicked(self, row, column):
        if column != 5:
            return
        item = self.table.item(row, 5)
        track_id = item.data(Qt.UserRole) if item else None
        if track_id is None:
            return
        self.db.toggle_favorite(track_id)
        self.refresh_view()

    def create_playlist(self):
        name, ok = QInputDialog.getText(self, "Новый плейлист", "Название плейлиста:")
        if not ok or not name.strip():
            return
        playlist_id = self.db.create_playlist(name)
        if playlist_id is None:
            QMessageBox.information(self, "Плейлист уже существует", "Плейлист с таким названием уже есть.")
            return
        self.current_view = ("playlist", playlist_id)
        self.refresh_playlist_nav()
        self.refresh_view()

    def import_tracks(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Импортировать музыку", "", AUDIO_FILTER)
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
        self.statusBar().showMessage(f"Добавлено новых треков: {added}", 4500)

    def selected_track_id(self):
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 1)
        return item.data(Qt.UserRole) if item else None

    def play_table_row(self, row, column):
        item = self.table.item(row, 1)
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
            QMessageBox.warning(self, "Файл не найден", f"Аудиофайл не найден:\n{path}")
            return
        self.current_track_id = track_id
        self.visualizer.reset_spectrum()
        try:
            self.player.load(path)
            self.player.play()
        except Exception as exc:
            QMessageBox.warning(self, "Ошибка воспроизведения", str(exc))
            return
        self.now_title.setText(title)
        self.now_artist.setText(artist)
        self.now_album.setText(album.upper() if album else "AFTERGLOW")
        self.panel_title.setText(title)
        self.panel_artist.setText(f"{artist}  ·  {album}" if album else artist)
        self.set_cover(cover)
        self.refresh_favorite_button()
        self.statusBar().showMessage(f"СЕЙЧАС ИГРАЕТ  ·  {title}", 3000)

    def set_cover(self, cover_path):
        pixmap = QPixmap(str(cover_path)) if cover_path and Path(cover_path).is_file() else QPixmap()
        if pixmap.isNull():
            fallback = Path(__file__).resolve().parent / "assets" / "los_angeles_night.jpg"
            pixmap = QPixmap(str(fallback)) if fallback.is_file() else QPixmap()

        if pixmap.isNull():
            self.art.setPixmap(QPixmap())
            self.art.setText("♫")
            self.panel_cover.setPixmap(QPixmap())
            return

        self.art.setPixmap(
            pixmap.scaled(58, 58, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        )
        self.art.setText("")
        self.panel_cover.setPixmap(
            pixmap.scaled(
                self.panel_cover.size(),
                Qt.KeepAspectRatioByExpanding,
                Qt.SmoothTransformation,
            )
        )
        self.panel_cover.setText("")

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
            self.statusBar().showMessage("Импортируй музыку, чтобы начать слушать.", 3500)

    def update_play_button(self, playing):
        playing = bool(playing)
        icon = "Ⅱ" if playing else "▶"
        self.play_btn.setText(icon)
        self.panel_play_btn.setText(icon)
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
        if hasattr(self, "panel_favorite_btn"):
            self.panel_favorite_btn.setText("♥" if active else "♡")
            self.panel_favorite_btn.setProperty("active", active)
            self.panel_favorite_btn.style().unpolish(self.panel_favorite_btn)
            self.panel_favorite_btn.style().polish(self.panel_favorite_btn)
            self.panel_favorite_btn.setToolTip(
                "Убрать из избранного" if active else "Добавить в избранное"
            )

    def add_selected_to_playlist(self):
        track_id = self.selected_track_id()
        if track_id is None:
            QMessageBox.information(self, "Выбери трек", "Сначала выбери композицию в списке.")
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
                self.now_title.setText("Ничего не воспроизводится")
                self.now_artist.setText("Выбери трек из библиотеки")
                self.now_album.setText("AFTERGLOW")
                self.panel_title.setText("Ничего не играет")
                self.panel_artist.setText("Выбери трек из своей библиотеки")
                self.set_cover("")
                self.update_play_button(False)
        self.refresh_everything()

    def table_context_menu(self, pos):
        row = self.table.rowAt(pos.y())
        if row < 0:
            return
        item = self.table.item(row, 1)
        if item is None:
            return
        track_id = item.data(Qt.UserRole)
        menu = QMenu(self)
        play_action = menu.addAction("Воспроизвести")
        fav_action = menu.addAction(
            "Убрать из избранного" if self.db.is_favorite(track_id) else "Добавить в избранное"
        )
        menu.addSeparator()
        add_action = menu.addAction("Добавить в плейлист…")
        remove_action = menu.addAction(
            "Убрать из плейлиста" if self.current_view[0] == "playlist" else "Удалить из библиотеки"
        )
        chosen = menu.exec(self.table.viewport().mapToGlobal(pos))
        if chosen == play_action:
            self.play_track(track_id)
        elif chosen == fav_action:
            self.db.toggle_favorite(track_id)
            self.refresh_view()
            self.refresh_favorite_button()
        elif chosen == add_action:
            self.table.setCurrentCell(row, 1)
            self.add_selected_to_playlist()
        elif chosen == remove_action:
            self.table.setCurrentCell(row, 1)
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
            "off": "Повтор выключен",
            "all": "Повторять весь список",
            "one": "Повторять текущий трек",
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
        self.statusBar().showMessage("Проблема воспроизведения: " + str(error_message), 9000)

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
