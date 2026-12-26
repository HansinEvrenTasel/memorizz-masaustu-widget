import os
import json
import sys
import shutil
from datetime import datetime
from PyQt5.QtWidgets import (QWidget, QLabel, QVBoxLayout, QPushButton, 
                             QHBoxLayout, QFrame, QApplication, QStackedWidget,
                             QFileDialog, QLineEdit, QTextEdit, QSizePolicy,
                             QScrollArea, QDateEdit, QDateTimeEdit, QComboBox, QFormLayout, QDialog, QSlider)
from PyQt5.QtCore import Qt, QPoint, QEvent, QPropertyAnimation, QRect, QTimer, QUrl, QSize, QBuffer, QIODevice, QDate, QDateTime
from PyQt5.QtGui import QFont, QPixmap

from PyQt5.QtMultimedia import QMediaPlayer, QMediaContent
import qtawesome as qta
from api.google_manager import GoogleCloudManager

class ConfirmDialog(QDialog):
    """Silme veya güncelleme işlemi öncesi güvenlik sorusu soran özel diyalog kutusu"""
    def __init__(self, action_name, parent=None):
        super().__init__(parent)
        self.setWindowTitle("İşlem Onayı")
        self.setFixedSize(300, 160)
        self.setStyleSheet("background-color: white; border-radius: 5px;")
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        
        layout = QVBoxLayout(self)
        self.label = QLabel(f"Bu {action_name} işlemini onaylıyor musunuz?\nDevam etmek için kutucuğa 'evet' yazın.", self)
        self.label.setStyleSheet("font-weight: bold; color: #333; font-size: 13px;")
        layout.addWidget(self.label)
        
        self.input_box = QLineEdit(self)
        self.input_box.setStyleSheet("border: 1px solid #ccc; padding: 6px; font-size: 14px;")
        layout.addWidget(self.input_box)
        
        btn_layout = QHBoxLayout()
        self.btn_cancel = QPushButton("İptal", self)
        self.btn_cancel.setStyleSheet("background-color: #aaa; color: white; padding: 8px; border-radius: 5px;")
        self.btn_cancel.clicked.connect(self.reject)
        
        self.btn_confirm = QPushButton("Onayla", self)
        self.btn_confirm.setStyleSheet("background-color: #ff5f56; color: white; padding: 8px; font-weight: bold; border-radius: 5px;")
        self.btn_confirm.clicked.connect(self.check_input)
        
        btn_layout.addWidget(self.btn_cancel)
        btn_layout.addWidget(self.btn_confirm)
        layout.addLayout(btn_layout)
        
        self.is_confirmed = False

    def check_input(self):
        if self.input_box.text().strip().lower() == "evet":
            self.is_confirmed = True
            self.accept()
        else:
            self.input_box.setStyleSheet("border: 1px solid red; padding: 6px;")
            self.input_box.clear()
            self.input_box.setPlaceholderText("Lütfen evet yazınız!")

class MarqueeLabel(QLabel):
    """Metin, verilen genişliği aşarsa kayan yazı (marquee) olarak gösterilir."""
    def __init__(self, text="", max_width=200, parent=None):
        super().__init__(parent)
        self.setFixedWidth(max_width)
        self._full_text = ""
        self._scroll_text = ""
        self._offset = 0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._scroll_step)
        self.set_text(text)

    def set_text(self, text):
        text = text or ""
        self._full_text = text
        self._offset = 0
        self._timer.stop()
        fm = self.fontMetrics()
        if fm.horizontalAdvance(text) > self.width():
            self._scroll_text = text + "     •     "
            self.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self.setText(text)
            self._timer.start(180)  # kayma hızı (ms)
        else:
            self.setAlignment(Qt.AlignCenter)
            self.setText(text)

    def _scroll_step(self):
        if not self._scroll_text:
            return
        self._offset = (self._offset + 1) % len(self._scroll_text)
        rotated = self._scroll_text[self._offset:] + self._scroll_text[:self._offset]
        self.setText(rotated)


class MusicPlayerDialog(QDialog):
    """Windows Media Player'da mp3 açılmış gibi görünen, açılır (pop-up) müzik kontrol penceresi."""
    def __init__(self, player, song_name, cover_pixmap, parent=None):
        super().__init__(parent)
        self.player = player
        self.setWindowTitle("Müzik Çalar")
        self.setFixedSize(300, 360)
        self.setWindowFlags(Qt.Tool | Qt.FramelessWindowHint)
        self.setStyleSheet("""
            QDialog { background-color: #202020; border: 1px solid #3a3a3a; border-radius: 8px; }
            QLabel { color: #eaeaea; }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 18)
        layout.setSpacing(10)

        top_row = QHBoxLayout()
        title_lbl = QLabel("🎧 Şimdi Çalıyor")
        title_lbl.setStyleSheet("color:#ff5f56; font-weight:bold; font-size:12px;")
        top_row.addWidget(title_lbl)
        top_row.addStretch()
        close_btn = QPushButton("✕")
        close_btn.setFixedSize(22, 22)
        close_btn.setCursor(Qt.PointingHandCursor)
        close_btn.setStyleSheet("QPushButton{background:transparent; color:#999; border:none;} QPushButton:hover{color:#fff;}")
        close_btn.clicked.connect(self.close)
        top_row.addWidget(close_btn)
        layout.addLayout(top_row)

        self.cover_label = QLabel()
        self.cover_label.setFixedSize(180, 180)
        self.cover_label.setAlignment(Qt.AlignCenter)
        self.cover_label.setPixmap(cover_pixmap.scaled(180, 180, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        layout.addWidget(self.cover_label, alignment=Qt.AlignCenter)

        self.name_label = MarqueeLabel(song_name, max_width=240)
        self.name_label.setStyleSheet("color: white; font-size: 13px; font-weight: bold;")
        layout.addWidget(self.name_label, alignment=Qt.AlignCenter)

        # İlerleme (seek) çubuğu — "video kontrolü" gibi sürükleyip konumu değiştirebilirsin
        seek_row = QHBoxLayout()
        self.time_current_lbl = QLabel("00:00")
        self.time_current_lbl.setStyleSheet("color:#aaa; font-size:10px;")
        self.seek_slider = QSlider(Qt.Horizontal)
        self.seek_slider.setRange(0, 0)
        self.seek_slider.sliderMoved.connect(self.player.setPosition)
        self.time_total_lbl = QLabel("00:00")
        self.time_total_lbl.setStyleSheet("color:#aaa; font-size:10px;")
        seek_row.addWidget(self.time_current_lbl)
        seek_row.addWidget(self.seek_slider)
        seek_row.addWidget(self.time_total_lbl)
        layout.addLayout(seek_row)

        controls_row = QHBoxLayout()
        controls_row.addStretch()
        self.play_pause_btn = QPushButton()
        self.play_pause_btn.setIconSize(QSize(18, 18))
        self.play_pause_btn.setFixedSize(44, 44)
        self.play_pause_btn.setCursor(Qt.PointingHandCursor)
        self.play_pause_btn.setStyleSheet("QPushButton{background-color:#ff5f56; border-radius:22px;} QPushButton:hover{background-color:#ff7b73;}")
        self.play_pause_btn.clicked.connect(self.toggle_play)
        controls_row.addWidget(self.play_pause_btn)
        controls_row.addStretch()
        layout.addLayout(controls_row)

        vol_row = QHBoxLayout()
        vol_icon_lbl = QLabel()
        vol_icon_lbl.setPixmap(qta.icon("fa5s.volume-up", color="#999").pixmap(14, 14))
        self.volume_slider = QSlider(Qt.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(self.player.volume())
        self.volume_slider.valueChanged.connect(self.player.setVolume)
        vol_row.addWidget(vol_icon_lbl)
        vol_row.addWidget(self.volume_slider)
        layout.addLayout(vol_row)

        self.player.durationChanged.connect(self._on_duration_changed)
        self.player.positionChanged.connect(self._on_position_changed)
        self.player.stateChanged.connect(self._on_state_changed)
        self._on_duration_changed(self.player.duration())
        self._on_position_changed(self.player.position())
        self._on_state_changed(self.player.state())

        self._drag_pos = None

    def toggle_play(self):
        if self.player.state() == QMediaPlayer.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def _on_state_changed(self, state):
        icon = qta.icon("fa5s.pause", color="white") if state == QMediaPlayer.PlayingState else qta.icon("fa5s.play", color="white")
        self.play_pause_btn.setIcon(icon)

    def _on_duration_changed(self, duration):
        self.seek_slider.setRange(0, duration)
        self.time_total_lbl.setText(self._format_time(duration))

    def _on_position_changed(self, position):
        if not self.seek_slider.isSliderDown():
            self.seek_slider.setValue(position)
        self.time_current_lbl.setText(self._format_time(position))

    @staticmethod
    def _format_time(ms):
        total_seconds = int(ms / 1000)
        return f"{total_seconds // 60:02d}:{total_seconds % 60:02d}"

    # Çerçevesiz pencereyi sürükleyebilmek için
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPos() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if self._drag_pos and event.buttons() == Qt.LeftButton:
            self.move(event.globalPos() - self._drag_pos)

    def closeEvent(self, event):
        try:
            self.player.durationChanged.disconnect(self._on_duration_changed)
            self.player.positionChanged.disconnect(self._on_position_changed)
            self.player.stateChanged.disconnect(self._on_state_changed)
        except TypeError:
            pass
        super().closeEvent(event)

class HediyeWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.MARGIN = 8 
        self._resizing = False
        self._resize_dir = ""
        self._is_dragging = False
        self._drag_start_pos = QPoint()
        self._is_animating = False 
        
        self.memories = []
        self.current_index = 0
        
        # Seçilen Dosya Yolları
        self.selected_file_path = None 
        self.selected_music_path = None
        self.selected_album_cover_path = None
        self.loaded_music_index = None      # Player'a en son hangi anının müziği yüklendi
        self.current_muzik_adi = ""         # O anki fotoğrafın parça adı (bilgi amaçlı)
        self.current_muzik_yolu = None      # O anki fotoğrafın parça dosya yolu
        self.current_cover_pixmap = None    # O anki fotoğrafın albüm kapağı
        self.music_popup = None             # Açık olan müzik pop-up'ı
        
        self.favorite_image_name = None
        self.settings_path = ""
        self.relationship_start_date = ""
        
        self.player = QMediaPlayer()
        # Not sayfasındaki otomatik dikey kayma ayarları
        self.note_scroll_timer = QTimer(self)
        self.note_scroll_timer.timeout.connect(self._scroll_note_step)
        self.note_scroll_pause_counter = 0
        
        self.initUI()
        self.oldPos = self.pos()

        for child in self.findChildren(QWidget):
            child.setMouseTracking(True)
        self.setMouseTracking(True)
        
        QApplication.instance().installEventFilter(self)
        self.load_data()

    def initUI(self):
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.resize(340, 520)
        self.setMinimumSize(300, 450)
        self.setMaximumSize(600, 800)

        base_layout = QVBoxLayout(self)
        base_layout.setContentsMargins(0, 0, 0, 0)
        base_layout.setSpacing(0)

        self.main_container = QWidget(self)
        self.main_container.setStyleSheet("background: transparent;")
        base_layout.addWidget(self.main_container)

        main_layout = QVBoxLayout(self.main_container)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0) 

        self.topbar = QFrame(self.main_container)
        self.topbar.setFixedHeight(30) 
        self.topbar.setStyleSheet("QFrame { background-color: rgba(240, 240, 240, 220); border-top-left-radius: 15px; border-top-right-radius: 15px; }")
        topbar_layout = QHBoxLayout(self.topbar)
        topbar_layout.setContentsMargins(10, 0, 10, 0)
        self.close_btn = QPushButton(self.topbar)
        self.close_btn.setFixedSize(16, 16)
        self.close_btn.setCursor(Qt.PointingHandCursor)
        self.close_btn.setIcon(qta.icon("fa5s.times", color="#8a1c17"))
        self.close_btn.setIconSize(QSize(8, 8))
        self.close_btn.setStyleSheet("QPushButton { background-color: #ff5f56; border-radius: 8px; border: 1px solid #e0443e; } QPushButton:hover { background-color: #ff3b30; }")
        self.close_btn.clicked.connect(QApplication.instance().quit)
        topbar_layout.addStretch() 
        topbar_layout.addWidget(self.close_btn)
        main_layout.addWidget(self.topbar)

        self.content_stack = QStackedWidget(self.main_container)
        self.content_stack.setStyleSheet("QStackedWidget { background-color: rgba(255, 255, 255, 220); border-bottom-left-radius: 15px; border-bottom-right-radius: 15px; }")
        
        arrow_style = "QPushButton { background: transparent; border: none; min-width: 40px; min-height: 100px; } QPushButton:hover { background-color: rgba(0,0,0,25); border-radius: 12px; }"
        self.icon_chevron_left = qta.icon("fa5s.chevron-left", color="#7a7a7a")
        self.icon_chevron_right = qta.icon("fa5s.chevron-right", color="#7a7a7a")
        self.icon_headphones = qta.icon("fa5s.headphones", color="#ff5f56")
        self.icon_music_note = qta.icon("fa5s.music", color="#ff5f56")
        self.icon_play = qta.icon("fa5s.play", color="white")
        self.icon_pause = qta.icon("fa5s.pause", color="white")

        # ==================== SAYFA 0: FOTOĞRAF ====================
        self.page_image = QWidget()
        self.page_image.setStyleSheet("background: transparent;")
        overlay_layout = QVBoxLayout(self.page_image)
        overlay_layout.setContentsMargins(15, 15, 15, 15)

        top_img_layout = QHBoxLayout()
        self.icon_heart_empty = qta.icon("fa5.heart", color="#999999")
        self.icon_heart_full = qta.icon("fa5s.heart", color="#e0245e")
        self.heart_btn = QPushButton(self.page_image)
        self.heart_btn.setIcon(self.icon_heart_empty)
        self.heart_btn.setIconSize(QSize(22, 22))
        self.heart_btn.setFixedSize(36, 36)
        self.heart_btn.setCursor(Qt.PointingHandCursor)
        self.heart_btn.setStyleSheet("QPushButton { background: transparent; border: none; border-radius: 18px; } QPushButton:hover { background: rgba(0,0,0,20); }")
        self.heart_btn.clicked.connect(self.toggle_favorite)
        top_img_layout.addWidget(self.heart_btn)

        self.music_nav_btn = QPushButton(self.page_image)
        self.music_nav_btn.setIcon(qta.icon("fa5s.music", color="#555555"))
        self.music_nav_btn.setIconSize(QSize(20, 20))
        self.music_nav_btn.setFixedSize(36, 36)
        self.music_nav_btn.setCursor(Qt.PointingHandCursor)
        self.music_nav_btn.setStyleSheet("QPushButton { background: transparent; border: none; border-radius: 18px; } QPushButton:hover { background: rgba(0,0,0,20); }")
        self.music_nav_btn.clicked.connect(self.open_music_popup)
        top_img_layout.addWidget(self.music_nav_btn)

        self.top_music_label = MarqueeLabel("", max_width=130)
        self.top_music_label.setStyleSheet(
            "color: #333; font-size: 11px; font-weight: bold; "
            "background-color: rgba(255,255,255,140); border-radius: 8px; padding: 4px 8px;"
        )
        top_img_layout.addWidget(self.top_music_label)
        top_img_layout.addStretch()
        
        mid_img_layout = QHBoxLayout()
        self.prev_btn_img = QPushButton(self.page_image)
        self.next_btn_img = QPushButton(self.page_image)
        self.prev_btn_img.setIcon(self.icon_chevron_left)
        self.next_btn_img.setIcon(self.icon_chevron_right)
        self.prev_btn_img.setIconSize(QSize(18, 18))
        self.next_btn_img.setIconSize(QSize(18, 18))
        self.prev_btn_img.setStyleSheet(arrow_style)
        self.next_btn_img.setStyleSheet(arrow_style)
        self.prev_btn_img.setCursor(Qt.PointingHandCursor)
        self.next_btn_img.setCursor(Qt.PointingHandCursor)
        self.prev_btn_img.clicked.connect(self.prev_memory)
        self.next_btn_img.clicked.connect(self.next_memory)

        self.image_placeholder = QLabel("Fotoğraf Yükleniyor...", self.page_image)
        self.image_placeholder.setAlignment(Qt.AlignCenter)
        self.image_placeholder.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.image_placeholder.setStyleSheet("font-size: 18px; color: #555; font-weight: bold;")
        
        mid_img_layout.addWidget(self.prev_btn_img)
        mid_img_layout.addWidget(self.image_placeholder, stretch=1)
        mid_img_layout.addWidget(self.next_btn_img)

        bottom_img_layout = QHBoxLayout()
        self.date_label = QLabel("Tarih...", self.page_image)
        self.date_label.setFont(QFont("Arial", 10, QFont.Bold))
        self.date_label.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Maximum)
        self.date_label.setStyleSheet("color: white; background: rgba(0,0,0,120); border-radius: 5px; padding: 5px;")
        
        bottom_img_layout.addStretch() 
        bottom_img_layout.addWidget(self.date_label)
        
        overlay_layout.addLayout(top_img_layout)
        overlay_layout.addLayout(mid_img_layout, stretch=1) 
        overlay_layout.addLayout(bottom_img_layout)
        self.content_stack.addWidget(self.page_image)

        # ==================== SAYFA 1: NOTLAR ====================
        self.page_note = QWidget()
        self.page_note.setStyleSheet("background: transparent;")
        note_main_layout = QVBoxLayout(self.page_note)
        note_main_layout.setContentsMargins(0, 0, 0, 0)
        note_main_layout.setSpacing(0)

        top_note_layout = QHBoxLayout()
        top_note_layout.addStretch()
        self.settings_btn = QPushButton(self.page_note)
        self.settings_btn.setIcon(qta.icon("fa5s.cog", color="#BEFFFFFF"))
        self.settings_btn.setIconSize(QSize(18, 18))
        self.settings_btn.setFixedSize(45, 45)
        self.settings_btn.setCursor(Qt.PointingHandCursor)
        self.settings_btn.setStyleSheet("QPushButton { background-color: rgba(120, 120, 120, 60); border: none; border-bottom-left-radius: 45px; } QPushButton:hover { background-color: rgba(120, 120, 120, 150); }")
        self.settings_btn.clicked.connect(self.open_add_new)
        top_note_layout.addWidget(self.settings_btn)
        
        note_content_layout = QVBoxLayout()
        note_content_layout.setContentsMargins(15, 0, 15, 15)

        mid_note_layout = QHBoxLayout()
        self.prev_btn_note = QPushButton(self.page_note)
        self.next_btn_note = QPushButton(self.page_note)
        self.prev_btn_note.setIcon(self.icon_chevron_left)
        self.next_btn_note.setIcon(self.icon_chevron_right)
        self.prev_btn_note.setIconSize(QSize(18, 18))
        self.next_btn_note.setIconSize(QSize(18, 18))
        self.prev_btn_note.setStyleSheet(arrow_style)
        self.next_btn_note.setStyleSheet(arrow_style)
        self.prev_btn_note.setCursor(Qt.PointingHandCursor)
        self.next_btn_note.setCursor(Qt.PointingHandCursor)
        self.prev_btn_note.clicked.connect(self.prev_memory)
        self.next_btn_note.clicked.connect(self.next_memory)

        # Uzun notlar için gizli kaydırma çubuklu, dikeyde genişletilmiş Scroll alanı
        self.note_scroll_area = QScrollArea(self.page_note)
        self.note_scroll_area.setWidgetResizable(True)
        self.note_scroll_area.setFixedHeight(220)  # Hizayı bozmadan kutuyu büyüten şık yükseklik
        self.note_scroll_area.setStyleSheet("background: transparent; border: none;")
        self.note_scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.note_scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        self.note_label = QLabel("Not Yükleniyor...", self.note_scroll_area)
        self.note_label.setAlignment(Qt.AlignCenter)
        self.note_label.setWordWrap(True)
        self.note_label.setStyleSheet("font-size: 16px; font-family: Arial; color: #333; font-style: italic; padding: 10px;")
        self.note_scroll_area.setWidget(self.note_label)

        mid_note_layout.addWidget(self.prev_btn_note)
        mid_note_layout.addWidget(self.note_scroll_area, stretch=1)  # Etiket yerine artık scroll alanını ekledik
        mid_note_layout.addWidget(self.next_btn_note)

        self.counter_label = QLabel("Sayaç Yükleniyor...", self.page_note)
        self.counter_label.setAlignment(Qt.AlignCenter)
        self.counter_label.setStyleSheet("font-size: 12px; color: #666; font-weight: bold; background: rgba(0,0,0,15); border-radius: 5px; padding: 6px;")

        note_content_layout.addStretch(1)
        note_content_layout.addLayout(mid_note_layout)
        note_content_layout.addStretch(1)
        note_content_layout.addWidget(self.counter_label)

        note_main_layout.addLayout(top_note_layout)
        note_main_layout.addLayout(note_content_layout)
        self.content_stack.addWidget(self.page_note)

        # ==================== SAYFA 2: AYARLAR (YENİ SCROLLABLE YAPI) ====================
        self.page_settings = QWidget()
        self.page_settings.setStyleSheet("background: transparent;")
        main_settings_layout = QVBoxLayout(self.page_settings)
        
        settings_top_layout = QHBoxLayout()
        self.back_btn = QPushButton("← Geri", self.page_settings)
        self.back_btn.setCursor(Qt.PointingHandCursor)
        self.back_btn.setStyleSheet("QPushButton { background: transparent; color: #555; font-size: 14px; font-weight: bold; border: none; }")
        self.back_btn.clicked.connect(lambda: self.content_stack.setCurrentIndex(1))
        settings_top_layout.addWidget(self.back_btn)
        settings_top_layout.addStretch()
        main_settings_layout.addLayout(settings_top_layout)

        # Scroll Alanı
        scroll_area = QScrollArea(self.page_settings)
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("QScrollArea { border: none; background: transparent; } QWidget#scroll_content { background: transparent; }")
        
        scroll_content = QWidget()
        scroll_content.setObjectName("scroll_content")
        form_layout = QFormLayout(scroll_content)
        form_layout.setContentsMargins(10, 10, 10, 10)
        form_layout.setSpacing(12)

        self.list_memories_btn = QPushButton("📋 Eklenen Anıları Listele")
        self.list_memories_btn.setStyleSheet("QPushButton { background-color: #2196F3; color: white; border-radius: 5px; padding: 10px; font-weight: bold; }")
        self.list_memories_btn.clicked.connect(self.open_memory_list)
        form_layout.addRow(self.list_memories_btn)

        # 1. Fotoğraf Seçimi
        self.select_photo_btn = QPushButton("📷 Fotoğraf Seç")
        self.select_photo_btn.setStyleSheet("QPushButton { background-color: #f0f0f0; border: 1px solid #ccc; border-radius: 5px; padding: 8px; }")
        self.select_photo_btn.clicked.connect(self.select_local_photo)
        self.selected_file_label = QLabel("Dosya: Yok")
        form_layout.addRow(self.select_photo_btn, self.selected_file_label)

        # 2. Fotoğraf Tarihi
        self.photo_date_input = QDateEdit(QDate.currentDate())
        self.photo_date_input.setCalendarPopup(True)
        self.photo_date_input.setStyleSheet("QDateEdit { padding: 5px; border: 1px solid #ccc; border-radius: 4px; }")
        form_layout.addRow("Fotoğraf Tarihi:", self.photo_date_input)

        # 3. Not Metni
        self.note_input = QTextEdit()
        self.note_input.setFixedHeight(60)
        self.note_input.setStyleSheet("QTextEdit { padding: 5px; border: 1px solid #ccc; border-radius: 4px; }")
        form_layout.addRow("Anı Notu:", self.note_input)

        # 4. Kilit Ayarı
        self.lock_combo = QComboBox()
        self.lock_combo.addItems(["HAYIR", "EVET"])
        self.lock_combo.setStyleSheet("QComboBox { padding: 5px; border: 1px solid #ccc; border-radius: 4px; }")
        self.lock_combo.currentTextChanged.connect(self.toggle_lock_date)
        form_layout.addRow("Kilitli Mi?:", self.lock_combo)

        # 5. Kilit Kalkma Tarihi/Saati
        self.lock_datetime_input = QDateTimeEdit(QDateTime.currentDateTime())
        self.lock_datetime_input.setCalendarPopup(True)
        self.lock_datetime_input.setEnabled(False)
        self.lock_datetime_input.setStyleSheet("QDateTimeEdit { padding: 5px; border: 1px solid #ccc; border-radius: 4px; }")
        form_layout.addRow("Kilidin Açılış Zamanı:", self.lock_datetime_input)

        # 6. Müzik Seçimi
        self.select_music_btn = QPushButton("🎵 Müzik Seç")
        self.select_music_btn.setStyleSheet("QPushButton { background-color: #f0f0f0; border: 1px solid #ccc; border-radius: 5px; padding: 8px; }")
        self.select_music_btn.clicked.connect(self.select_music_file)
        self.selected_music_label = QLabel("Müzik: Yok")
        form_layout.addRow(self.select_music_btn, self.selected_music_label)

        # 7. Albüm Kapağı Seçimi
        self.select_cover_btn = QPushButton("🖼️ Albüm Kapağı Seç")
        self.select_cover_btn.setStyleSheet("QPushButton { background-color: #f0f0f0; border: 1px solid #ccc; border-radius: 5px; padding: 8px; }")
        self.select_cover_btn.clicked.connect(self.select_album_cover_file)
        self.selected_cover_label = QLabel("Kapak: Yok")
        form_layout.addRow(self.select_cover_btn, self.selected_cover_label)

        # 8. Sayaç (İlişki) Başlangıç Tarihi
        self.rel_start_date_input = QDateEdit()
        self.rel_start_date_input.setCalendarPopup(True)
        self.rel_start_date_input.setStyleSheet("QDateEdit { padding: 5px; border: 1px solid #ccc; border-radius: 4px; }")
        form_layout.addRow("Sayaç Başlangıç:", self.rel_start_date_input)
        
        # İlişki tarihi kaydedici buton
        self.save_settings_btn = QPushButton("⚙️ Sadece Ayarları Kaydet")
        self.save_settings_btn.setStyleSheet("QPushButton { background-color: #555; color: white; border-radius: 5px; padding: 8px; }")
        self.save_settings_btn.clicked.connect(self.save_general_settings)
        form_layout.addRow("", self.save_settings_btn)

        scroll_area.setWidget(scroll_content)
        main_settings_layout.addWidget(scroll_area)

        self.save_btn = QPushButton("☁️ Buluta Kaydet (Anı Ekle)")
        self.save_btn.setStyleSheet("QPushButton { background-color: #4CAF50; color: white; border-radius: 5px; padding: 10px; font-weight: bold; margin: 5px; }")
        self.save_btn.clicked.connect(self.handle_save_button)
        main_settings_layout.addWidget(self.save_btn)

        self.content_stack.addWidget(self.page_settings)

        
        # ==================== SAYFA 4: ANI LİSTESİ ====================
        self.page_list = QWidget()
        self.page_list.setStyleSheet("background: transparent;")
        list_main_layout = QVBoxLayout(self.page_list)
        
        list_top_layout = QHBoxLayout()
        self.list_back_btn = QPushButton("← Geri", self.page_list)
        self.list_back_btn.setCursor(Qt.PointingHandCursor)
        self.list_back_btn.setStyleSheet("QPushButton { background: transparent; color: #555; font-size: 14px; font-weight: bold; border: none; }")
        self.list_back_btn.clicked.connect(lambda: self.content_stack.setCurrentIndex(2))
        list_top_layout.addWidget(self.list_back_btn)
        list_top_layout.addStretch()
        list_main_layout.addLayout(list_top_layout)

        self.list_scroll = QScrollArea(self.page_list)
        self.list_scroll.setWidgetResizable(True)
        self.list_scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")
        
        self.list_content = QWidget()
        self.list_content_layout = QVBoxLayout(self.list_content)
        self.list_content_layout.setAlignment(Qt.AlignTop)
        self.list_scroll.setWidget(self.list_content)
        
        list_main_layout.addWidget(self.list_scroll)
        self.content_stack.addWidget(self.page_list)


        main_layout.addWidget(self.content_stack, stretch=1)

    # --- AYARLAR VE FORM METOTLARI ---
    def toggle_lock_date(self, text):
        if text == "EVET":
            self.lock_datetime_input.setEnabled(True)
        else:
            self.lock_datetime_input.setEnabled(False)

    def select_local_photo(self):
        file_name, _ = QFileDialog.getOpenFileName(self, "Fotoğraf Seç", "", "Resim Dosyaları (*.png *.jpg *.jpeg)")
        if file_name:
            self.selected_file_path = file_name
            self.selected_file_label.setText(f"Seçilen: {os.path.basename(file_name)}")

    def select_music_file(self):
        file_name, _ = QFileDialog.getOpenFileName(self, "Müzik Seç", "", "Ses Dosyaları (*.mp3 *.wav)")
        if file_name:
            self.selected_music_path = file_name
            self.selected_music_label.setText(f"Seçilen: {os.path.basename(file_name)}")

    def select_album_cover_file(self):
        file_name, _ = QFileDialog.getOpenFileName(self, "Albüm Kapağı Seç", "", "Resim Dosyaları (*.png *.jpg *.jpeg)")
        if file_name:
            self.selected_album_cover_path = file_name
            self.selected_cover_label.setText(f"Seçilen: {os.path.basename(file_name)}")

    def save_general_settings(self):
        self.relationship_start_date = self.rel_start_date_input.date().toString("yyyy-MM-dd")
        self.save_settings_to_file()
        self.update_counter_label()
        self.save_settings_btn.setText("✅ Ayarlar Kaydedildi!")
        QTimer.singleShot(2000, lambda: self.save_settings_btn.setText("⚙️ Sadece Ayarları Kaydet"))

    def toggle_favorite(self):
        if not self.memories: return
        current_name = str(self.memories[self.current_index].get('Resim_Adi', '')).strip()
        if self.favorite_image_name == current_name:
            self.favorite_image_name = None
        else:
            self.favorite_image_name = current_name
        self.save_settings_to_file()
        self.update_heart_ui()

    def save_settings_to_file(self):
        if self.settings_path:
            try:
                data = {
                    "favorite_image": self.favorite_image_name,
                    "relationship_start_date": self.relationship_start_date
                }
                with open(self.settings_path, 'w') as f:
                    json.dump(data, f)
            except Exception as e:
                print(f"Ayarlar kaydedilemedi: {e}")

    def update_heart_ui(self):
        if not self.memories: return
        current_name = str(self.memories[self.current_index].get('Resim_Adi', '')).strip()
        if self.favorite_image_name == current_name and current_name != "":
            self.heart_btn.setIcon(self.icon_heart_full)
        else:
            self.heart_btn.setIcon(self.icon_heart_empty)

    def _qta_data_uri(self, icon_name, color, size=16):
        pixmap = qta.icon(icon_name, color=color).pixmap(size, size)
        buf = QBuffer()
        buf.open(QIODevice.WriteOnly)
        pixmap.save(buf, "PNG")
        b64 = bytes(buf.data().toBase64()).decode()
        buf.close()
        return f"data:image/png;base64,{b64}"

    def update_counter_label(self):
        if self.relationship_start_date:
            try:
                start_date = datetime.strptime(self.relationship_start_date, "%Y-%m-%d")
                now = datetime.now()
                diff = now - start_date
                
                years = diff.days // 365
                remaining_days = diff.days % 365
                months = remaining_days // 30
                days = remaining_days % 30
                
                self.counter_label.setText(f"Birlikte geçen: {years} Yıl, {months} Ay, {days} Gün")
            except:
                self.counter_label.setText("Sayaç hesaplanamadı.")
        else:
            self.counter_label.setText("Başlangıç tarihi ayarlanmadı.")

    # --- YÜKLEME VE API ---
    def load_data(self):
        # 1. Kullanıcının bilgisayarında "Belgeler" içinde kalıcı bir klasör yarat
        user_docs = os.path.join(os.path.expanduser('~'), 'Documents', 'Hediye_Anilarim')
        if not os.path.exists(user_docs):
            os.makedirs(user_docs)

        self.settings_path = os.path.join(user_docs, 'settings.json')
        self.assets_dir = os.path.join(user_docs, 'assets')
        if not os.path.exists(self.assets_dir):
            os.makedirs(self.assets_dir)

        # 2. EXE içine gömdüğümüz Google izin dosyalarını bul
        if hasattr(sys, '_MEIPASS'):
            bundle_dir = sys._MEIPASS
        else:
            # Eğer koddan (VScode vb.) çalıştırılıyorsa main.py'nin olduğu ana dizin
            bundle_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))

        bundled_cred = os.path.join(bundle_dir, 'credentials.json')
        bundled_token = os.path.join(bundle_dir, 'token.json')

        doc_cred_path = os.path.join(user_docs, 'credentials.json')
        doc_token_path = os.path.join(user_docs, 'token.json')

        # 3. Dosyaları EXE içinden kalıcı klasöre kopyala (sadece ilk açılışta veya yoksa yapar)
        try:
            if not os.path.exists(doc_cred_path) and os.path.exists(bundled_cred):
                shutil.copy(bundled_cred, doc_cred_path)
            if not os.path.exists(doc_token_path) and os.path.exists(bundled_token):
                shutil.copy(bundled_token, doc_token_path)
        except Exception as e:
            print(f"Dosya kopyalama hatası: {e}")

        # Ayarları Yükle
        try:
            if os.path.exists(self.settings_path):
                with open(self.settings_path, 'r') as f:
                    data = json.load(f)
                    self.favorite_image_name = data.get("favorite_image")
                    self.relationship_start_date = data.get("relationship_start_date", "")
                    if self.relationship_start_date:
                        qdate = QDate.fromString(self.relationship_start_date, "yyyy-MM-dd")
                        if qdate.isValid(): self.rel_start_date_input.setDate(qdate)
        except: pass

        self.update_counter_label()

        # Google API Bağlantısı (Artık belgelerimdeki dosyaları kullanıyor)
        self.api = GoogleCloudManager(credentials_path=doc_cred_path, token_path=doc_token_path)
        if self.api.connect():
            self.memories = self.api.get_all_memories()
            if self.memories:
                self.current_index = 0
                if self.favorite_image_name:
                    for i, mem in enumerate(self.memories):
                        if str(mem.get('Resim_Adi', '')).strip() == self.favorite_image_name:
                            self.current_index = i
                            break
                self.update_ui_with_memory()
            else:
                self.note_label.setText("Anı yok...")
        else:
            self.note_label.setText("Google Drive'a bağlanılamadı!\nİnternet bağlantınızı kontrol edin.")

    def update_ui_with_memory(self):
        if not self.memories: return
        memory = self.memories[self.current_index]
        
        self.update_heart_ui()
        # NOT: self.player.stop() / setMedia() BURADAN KALDIRILDI.
        # Böylece fotoğraflar arasında gezinmek çalan müziği KESMEZ/DEĞİŞTİRMEZ.
        
        album_kapagi_adi = str(memory.get('Album_Kapagi', '')).strip()
        if album_kapagi_adi:
            kapak_yolu = os.path.join(self.assets_dir, album_kapagi_adi)
            if os.path.exists(kapak_yolu):
                self.current_cover_pixmap = QPixmap(kapak_yolu).scaled(180, 180, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            else:
                self.current_cover_pixmap = self.icon_headphones.pixmap(180, 180)
                QApplication.processEvents()
                indirilen_kapak = self.api.download_image(album_kapagi_adi, self.assets_dir)
                if indirilen_kapak:
                    self.current_cover_pixmap = QPixmap(indirilen_kapak).scaled(180, 180, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        else:
            self.current_cover_pixmap = self.icon_headphones.pixmap(180, 180)
        
        kilitli_mi = str(memory.get('Kilitli_Mi', 'HAYIR')).strip().upper()
        acilis_tarihi_str = str(memory.get('Acilis_Tarihi', '')).strip()
        is_locked = False
        kalan_gun = 0
        
        if kilitli_mi == 'EVET' and acilis_tarihi_str:
            try:
                fmt = "%d.%m.%Y %H:%M" if " " in acilis_tarihi_str else "%d.%m.%Y"
                acilis_tarihi = datetime.strptime(acilis_tarihi_str, fmt)
                if datetime.now() < acilis_tarihi:
                    is_locked = True
                    diff = acilis_tarihi - datetime.now()
                    kalan_gun = diff.days
            except: pass

        if is_locked:
            lock_small = self._qta_data_uri("fa5s.lock", "#ffffff", 12)
            self.date_label.setText(f'Gizli Anı <img src="{lock_small}">')
            hourglass_small = self._qta_data_uri("fa5s.hourglass-half", "#333333", 13)
            self.note_label.setText(f'Kilitli... Kalan: {kalan_gun} gün! <img src="{hourglass_small}">')
            self.image_placeholder.setPixmap(QPixmap())
            lock_big = self._qta_data_uri("fa5s.lock", "#d4a017", 44)
            self.image_placeholder.setText(f'<div align="center"><img src="{lock_big}"><p><b>Sürpriz!</b></p></div>')
            self.current_muzik_adi = "Kilitli anının müziği sürpriz!"
            self.current_muzik_yolu = None
            self.top_music_label.set_text(self.current_muzik_adi)
            return

        self.date_label.setText(str(memory.get('Tarih', 'Tarih Yok')))
        self.note_label.setText(str(memory.get('Not', '')))
        # Yeni anıya geçildiğinde kaydırma sayacını sıfırla ve otomatik akışı başlat
        self.note_scroll_timer.stop()
        self.note_scroll_area.verticalScrollBar().setValue(0)
        self.note_scroll_pause_counter = 60  # Başlangıçta en üstte 3 saniye sabit beklesin (okuyabilmek için)
        self.note_scroll_timer.start(50)     # Her 50 milisaniyede 1 piksel pürüzsüzce yukarı kaysın
        
        muzik_adi = str(memory.get('Muzik_Adi', '')).strip()
        
        if muzik_adi:
            muzik_yolu = os.path.join(self.assets_dir, muzik_adi)
            if not os.path.exists(muzik_yolu):
                QApplication.processEvents()
                muzik_yolu = self.api.download_image(muzik_adi, self.assets_dir)
            
            if muzik_yolu:
                self.current_muzik_adi = muzik_adi
                self.current_muzik_yolu = muzik_yolu
            else:
                self.current_muzik_adi = "Müzik Drive'da bulunamadı"
                self.current_muzik_yolu = None
        else:
            self.current_muzik_adi = "Bu anıya özel müzik yok"
            self.current_muzik_yolu = None
        
        self.top_music_label.set_text(self.current_muzik_adi)
        
        resim_adi = str(memory.get('Resim_Adi', '')).strip()
        if not resim_adi: return
        resim_yolu = os.path.join(self.assets_dir, resim_adi)
        if os.path.exists(resim_yolu):
            self.gorseli_ekrana_bas(resim_yolu)
        else:
            downloading_icon = self._qta_data_uri("fa5s.hourglass-half", "#888888", 16)
            self.image_placeholder.setText(f'İndiriliyor... <img src="{downloading_icon}">')
            self.image_placeholder.setPixmap(QPixmap()) 
            QApplication.processEvents() 
            indirilen_yol = self.api.download_image(resim_adi, self.assets_dir)
            if indirilen_yol: self.gorseli_ekrana_bas(indirilen_yol)

    # --- DİNAMİK POLAROİD ---
    def gorseli_ekrana_bas(self, resim_yolu):
        self.current_pixmap = QPixmap(resim_yolu)
        self.image_placeholder.setText("")
        self.adjust_window_to_image()

    def adjust_window_to_image(self):
        if not hasattr(self, 'current_pixmap') or self.current_pixmap.isNull(): return
        img_w = self.current_pixmap.width()
        img_h = self.current_pixmap.height()
        if img_w == 0 or img_h == 0: return

        ratio = img_h / img_w
        current_w = self.width()
        target_h = int((current_w - 30) * ratio + 140)
        target_h = max(self.minimumHeight(), min(target_h, self.maximumHeight()))

        self.resize_anim = QPropertyAnimation(self, b"size")
        self.resize_anim.setDuration(300)
        self.resize_anim.setStartValue(self.size())
        self.resize_anim.setEndValue(QSize(current_w, target_h))
        self.resize_anim.finished.connect(self.update_image_display)
        self.resize_anim.start()

    def update_image_display(self):
        if not hasattr(self, 'current_pixmap') or self.current_pixmap.isNull(): return
        w, h = self.image_placeholder.width(), self.image_placeholder.height()
        if w > 0 and h > 0:
            self.image_placeholder.setPixmap(self.current_pixmap.scaled(w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, 'resize_timer'): self.resize_timer.stop()
        else:
            self.resize_timer = QTimer()
            self.resize_timer.setSingleShot(True)
            self.resize_timer.timeout.connect(self.update_image_display)
        self.resize_timer.start(50)

    # --- DİĞER FONKSİYONLAR ---
    def open_music_popup(self):
        if not self.memories:
            return

        # ÇÖZÜM 1: Zaten açık bir müzik penceresi varsa, önce onu kapatalım.
        if self.music_popup is not None:
            self.music_popup.close()
            self.music_popup = None

        # Sadece farklı bir anıya geçilmişse çalar yeniden yüklenir.
        # Aynı anı için tekrar açılırsa çalmakta olan müzik kesintiye uğramaz.
        if self.loaded_music_index != self.current_index:
            self.player.stop()
            if self.current_muzik_yolu and os.path.exists(self.current_muzik_yolu):
                self.player.setMedia(QMediaContent(QUrl.fromLocalFile(self.current_muzik_yolu)))
            else:
                self.player.setMedia(QMediaContent())
            self.loaded_music_index = self.current_index

        cover = self.current_cover_pixmap if self.current_cover_pixmap else self.icon_headphones.pixmap(180, 180)
        song_name = self.current_muzik_adi if self.current_muzik_adi else "Bu anıya özel müzik yok"

        # ÇÖZÜM 2: Ebeveyn olarak 'self' yerine 'None' gönderiyoruz. 
        # Böylece ana pencereden tamamen bağımsız, özgürce sürüklenebilen bir pencere oluyor.
        self.music_popup = MusicPlayerDialog(self.player, song_name, cover, None)
        
        if not self.current_muzik_yolu:
            self.music_popup.play_pause_btn.setEnabled(False)
            
        self.music_popup.show()

    def upload_new_memory(self):
        if not self.selected_file_path: return
        
        # Form Verilerini Topla
        not_metni = self.note_input.toPlainText()
        photo_date = self.photo_date_input.date().toString("dd.MM.yyyy")
        kilit_durumu = self.lock_combo.currentText()
        kilit_tarihi = self.lock_datetime_input.dateTime().toString("dd.MM.yyyy HH:mm") if kilit_durumu == "EVET" else ""
        
        self.save_btn.setText("⏳ Buluta Yükleniyor... Lütfen Bekle")
        QApplication.processEvents()
        
        basarili_mi, mesaj = self.api.upload_memory(
            self.selected_file_path, 
            not_metni, 
            photo_date, 
            kilit_durumu, 
            kilit_tarihi,
            self.selected_music_path,
            self.selected_album_cover_path
        )
        
        if basarili_mi:
            self.save_btn.setText("✅ Başarıyla Yüklendi!")
            self.note_input.clear()
            self.selected_file_path = None
            self.selected_music_path = None
            self.selected_album_cover_path = None
            self.selected_file_label.setText("Dosya: Yok")
            self.selected_music_label.setText("Müzik: Yok")
            self.selected_cover_label.setText("Kapak: Yok")
            
            self.memories = self.api.get_all_memories()
            self.current_index = len(self.memories) - 1 
            self.update_ui_with_memory()
            QTimer.singleShot(2000, lambda: self.content_stack.setCurrentIndex(0))
        else:
            self.save_btn.setText("❌ Yükleme Hatası!")

    def next_memory(self):
        if self.memories:
            self.current_index = (self.current_index + 1) % len(self.memories)
            self.update_ui_with_memory()

    def prev_memory(self):
        if self.memories:
            self.current_index = (self.current_index - 1) % len(self.memories)
            self.update_ui_with_memory()

    def _is_interactive(self, widget):
        while widget:
            if isinstance(widget, (QPushButton, QTextEdit, QLineEdit, QComboBox, QDateEdit, QDateTimeEdit)): return True
            widget = widget.parentWidget()
        return False

    def flip_page(self):
        if self.content_stack.currentIndex() in [2, 3, 4]: return
        if self._is_animating: return
        self._is_animating = True
        pixmap_current = self.main_container.grab()
        next_index = 1 if self.content_stack.currentIndex() == 0 else 0
        self.content_stack.setCurrentIndex(next_index)
        QApplication.processEvents()
        pixmap_next = self.main_container.grab()
        self.main_container.hide()
        self.anim_label = QLabel(self)
        self.anim_label.setStyleSheet("background: transparent;")
        self.anim_label.setScaledContents(True) 
        self.anim_label.setPixmap(pixmap_current)
        self.anim_label.setGeometry(self.rect())
        self.anim_label.show()
        self.anim_out = QPropertyAnimation(self.anim_label, b"geometry")
        self.anim_out.setDuration(150)
        rect = self.rect()
        self.anim_out.setStartValue(rect)
        self.anim_out.setEndValue(QRect(rect.x() + rect.width() // 2, rect.y(), 0, rect.height()))
        self.anim_out.finished.connect(lambda: self.flip_page_part2(pixmap_next, rect))
        self.anim_out.start()

    def flip_page_part2(self, pixmap_next, original_rect):
        self.anim_label.setPixmap(pixmap_next)
        self.anim_in = QPropertyAnimation(self.anim_label, b"geometry")
        self.anim_in.setDuration(150)
        self.anim_in.setStartValue(QRect(original_rect.x() + original_rect.width() // 2, original_rect.y(), 0, original_rect.height()))
        self.anim_in.setEndValue(original_rect)
        self.anim_in.finished.connect(self.flip_page_done)
        self.anim_in.start()

    def flip_page_done(self):
        self.anim_label.deleteLater()
        self.main_container.show()
        self._is_animating = False

    def get_resize_dir(self, global_pos):
        pos = self.mapFromGlobal(global_pos)
        x, y, w, h = pos.x(), pos.y(), self.width(), self.height()
        dir_ = ""
        if y <= self.MARGIN: dir_ += "top"
        elif y >= h - self.MARGIN: dir_ += "bottom"
        if x <= self.MARGIN: dir_ += "left"
        elif x >= w - self.MARGIN: dir_ += "right"
        return dir_

    def eventFilter(self, obj, event):
        if self._is_animating: return super().eventFilter(obj, event)
        if event.type() in [QEvent.MouseMove, QEvent.MouseButtonPress, QEvent.MouseButtonRelease]:
            widget_under_mouse = QApplication.widgetAt(event.globalPos())
            
            # ---> EKLENEN KISIM: Müzik penceresini tamamen serbest bırakmak için <---
            if hasattr(self, 'music_popup') and self.music_popup is not None:
                if widget_under_mouse == self.music_popup or self.music_popup.isAncestorOf(widget_under_mouse):
                    return super().eventFilter(obj, event) # İşlemi pop-up'a devret
            # -------------------------------------------------------------------------
            
            if widget_under_mouse and self._is_interactive(widget_under_mouse) and not self._resizing:
                return super().eventFilter(obj, event)
                
            if event.type() == QEvent.MouseMove:
                if not self._resizing and event.buttons() == Qt.NoButton:
                    dir_ = self.get_resize_dir(event.globalPos())
                    if dir_ in ["top", "bottom"]: self.setCursor(Qt.SizeVerCursor)
                    elif dir_ in ["left", "right"]: self.setCursor(Qt.SizeHorCursor)
                    elif dir_ in ["topleft", "bottomright"]: self.setCursor(Qt.SizeFDiagCursor)
                    elif dir_ in ["topright", "bottomleft"]: self.setCursor(Qt.SizeBDiagCursor)
                    else: self.setCursor(Qt.ArrowCursor)
                elif event.buttons() == Qt.LeftButton:
                    if self._resizing:
                        delta = event.globalPos() - self.oldPos
                        geom = self.oldGeom
                        new_x, new_y, new_w, new_h = geom.x(), geom.y(), geom.width(), geom.height()
                        if "left" in self._resize_dir:
                            new_w -= delta.x()
                            if self.minimumWidth() <= new_w <= self.maximumWidth(): new_x += delta.x()
                            else: new_w = geom.width()
                        elif "right" in self._resize_dir: new_w += delta.x()
                        if "top" in self._resize_dir:
                            new_h -= delta.y()
                            if self.minimumHeight() <= new_h <= self.maximumHeight(): new_y += delta.y()
                            else: new_h = geom.height()
                        elif "bottom" in self._resize_dir: new_h += delta.y()
                        self.setGeometry(new_x, new_y, new_w, new_h)
                    else:
                        if (event.globalPos() - self._drag_start_pos).manhattanLength() > 3:
                            self._is_dragging = True
                            delta = QPoint(event.globalPos() - self.oldPos)
                            self.move(self.x() + delta.x(), self.y() + delta.y())
                            self.oldPos = event.globalPos()
            elif event.type() == QEvent.MouseButtonPress:
                if event.button() == Qt.LeftButton:
                    self._resize_dir = self.get_resize_dir(event.globalPos())
                    if self._resize_dir:
                        self._resizing = True
                        self.oldGeom = self.geometry()
                        self.oldPos = event.globalPos()
                    else:
                        self._resizing = False
                        self.oldPos = event.globalPos()
                        self._drag_start_pos = event.globalPos()
                        self._is_dragging = False
            elif event.type() == QEvent.MouseButtonRelease:
                if event.button() == Qt.LeftButton:
                    if not self._resizing and not self._is_dragging:
                        local_pos = self.content_stack.mapFromGlobal(event.globalPos())
                        if self.content_stack.rect().contains(local_pos):
                            self.flip_page()
                    if self._resizing and ("left" in self._resize_dir or "right" in self._resize_dir):
                        self.adjust_window_to_image()
                self._resizing = False
                self._is_dragging = False
                self.setCursor(Qt.ArrowCursor)
        return super().eventFilter(obj, event)

    def open_add_new(self):
        self.is_editing = False
        self.editing_memory_data = None
        self.note_input.clear()
        self.photo_date_input.setDate(QDate.currentDate())
        self.lock_combo.setCurrentIndex(0)
        self.lock_datetime_input.setDateTime(QDateTime.currentDateTime())
        self.selected_file_path = None
        self.selected_music_path = None
        self.selected_album_cover_path = None
        self.selected_file_label.setText("Dosya: Yok")
        self.selected_music_label.setText("Müzik: Yok")
        self.selected_cover_label.setText("Kapak: Yok")
        self.save_btn.setText("☁️ Buluta Kaydet (Anı Ekle)")
        self.content_stack.setCurrentIndex(2)

    def open_edit(self, mem):
        self.is_editing = True
        self.editing_memory_data = mem
        self.note_input.setPlainText(str(mem.get('Not', '')))
        
        photo_date = str(mem.get('Tarih', ''))
        if photo_date:
            try: self.photo_date_input.setDate(QDate.fromString(photo_date, "dd.MM.yyyy"))
            except: pass
            
        kilitli_mi = str(mem.get('Kilitli_Mi', 'HAYIR')).upper()
        self.lock_combo.setCurrentText(kilitli_mi)
        
        acilis_tarihi = str(mem.get('Acilis_Tarihi', ''))
        if kilitli_mi == 'EVET' and acilis_tarihi:
            try:
                fmt = "%d.%m.%Y %H:%M" if " " in acilis_tarihi else "%d.%m.%Y"
                dt = datetime.strptime(acilis_tarihi, fmt)
                self.lock_datetime_input.setDateTime(QDateTime(dt.year, dt.month, dt.day, dt.hour, dt.minute))
            except: pass
            
        self.selected_file_path = None
        self.selected_music_path = None
        self.selected_album_cover_path = None
        self.selected_file_label.setText(f"Mevcut: {mem.get('Resim_Adi', 'Yok')}")
        self.selected_music_label.setText(f"Mevcut: {mem.get('Muzik_Adi', 'Yok')}")
        self.selected_cover_label.setText(f"Mevcut: {mem.get('Album_Kapagi', 'Yok')}")
        self.save_btn.setText("☁️ Güncelle (Anıyı Düzenle)")
        self.content_stack.setCurrentIndex(2)

    def open_memory_list(self):
        for i in reversed(range(self.list_content_layout.count())): 
            widget = self.list_content_layout.itemAt(i).widget()
            if widget: widget.deleteLater()
            
        for mem in self.memories:
            is_locked = False
            if str(mem.get('Kilitli_Mi', 'HAYIR')).upper() == 'EVET':
                acilis_tarihi_str = str(mem.get('Acilis_Tarihi', '')).strip()
                if acilis_tarihi_str:
                    try:
                        fmt = "%d.%m.%Y %H:%M" if " " in acilis_tarihi_str else "%d.%m.%Y"
                        ac_date = datetime.strptime(acilis_tarihi_str, fmt)
                        if datetime.now() < ac_date: is_locked = True
                    except: pass
            
            row_frame = QFrame()
            row_frame.setStyleSheet("QFrame { background-color: rgba(255,255,255,180); border-radius: 5px; margin-bottom: 5px; }")
            row_layout = QHBoxLayout(row_frame)
            row_layout.setContentsMargins(5, 5, 5, 5)
            
            if is_locked:
                lbl = QLabel(f"ID: {mem.get('ID', '?')} - 🔒 Kilitli Anı")
                lbl.setStyleSheet("color: #777; font-weight: bold; padding: 5px;")
                row_layout.addWidget(lbl, stretch=1)
                
                btn_del = QPushButton("Sil")
                btn_del.setStyleSheet("background-color: #ff5f56; color: white; border-radius: 3px; padding: 5px;")
                btn_del.clicked.connect(lambda checked, m_id=mem.get('ID'): self.delete_memory_ui(m_id))
                row_layout.addWidget(btn_del)
            else:
                info = f"ID: {mem.get('ID', '?')} | {mem.get('Tarih', '')}\n{str(mem.get('Not', ''))[:20]}..."
                lbl = QLabel(info)
                lbl.setStyleSheet("color: #333; padding: 5px; font-size: 11px;")
                row_layout.addWidget(lbl, stretch=1)
                
                btn_edit = QPushButton("Düzenle")
                btn_edit.setStyleSheet("background-color: #2196F3; color: white; border-radius: 3px; padding: 5px;")
                btn_edit.clicked.connect(lambda checked, m=mem: self.open_edit(m))
                row_layout.addWidget(btn_edit)
                
                btn_del = QPushButton("Sil")
                btn_del.setStyleSheet("background-color: #ff5f56; color: white; border-radius: 3px; padding: 5px;")
                btn_del.clicked.connect(lambda checked, m_id=mem.get('ID'): self.delete_memory_ui(m_id))
                row_layout.addWidget(btn_del)
                
            self.list_content_layout.addWidget(row_frame)
        self.content_stack.setCurrentIndex(3)

    def delete_memory_ui(self, mem_id):
        dialog = ConfirmDialog("SİLME", self)
        if dialog.exec_() == QDialog.Accepted and dialog.is_confirmed:
            self.list_back_btn.setText("⏳ Siliniyor...")
            QApplication.processEvents()
            
            basarili_mi, mesaj = self.api.delete_memory(mem_id)
            if basarili_mi:
                self.memories = self.api.get_all_memories()
                if self.current_index >= len(self.memories):
                    self.current_index = max(0, len(self.memories) - 1)
                self.update_ui_with_memory()
                self.open_memory_list()
            self.list_back_btn.setText("← Geri")

    def handle_save_button(self):
        if hasattr(self, 'is_editing') and self.is_editing:
            self.update_existing_memory()
        else:
            self.upload_new_memory()

    def _scroll_note_step(self):
        bar = self.note_scroll_area.verticalScrollBar()
        max_val = bar.maximum()
        
        # Eğer yazı kısa ise ve dikeyde taşmıyorsa kaydırmaya gerek yoktur, durdur.
        if max_val <= 0:
            self.note_scroll_timer.stop()
            return
            
        # Bekleme sayacı devredeyse (üstte veya altta duraklama anları) akışı beklet
        if self.note_scroll_pause_counter > 0:
            self.note_scroll_pause_counter -= 1
            return
            
        curr_val = bar.value()
        if curr_val < max_val:
            bar.setValue(curr_val + 1)
            # En alt sınıra tam olarak ulaştığı anı yakala
            if bar.value() >= max_val:
                self.note_scroll_pause_counter = 60  # En alttaki son satırların okunması için 3 saniye bekle
        else:
            # Bekleme bitti, en başa pürüzsüzce geri dön
            bar.setValue(0)
            self.note_scroll_pause_counter = 40  # En başta tekrar akmaya başlamadan önce 2 saniye bekle

    def update_existing_memory(self):
        dialog = ConfirmDialog("GÜNCELLEME", self)
        if dialog.exec_() == QDialog.Accepted and dialog.is_confirmed:
            not_metni = self.note_input.toPlainText()
            photo_date = self.photo_date_input.date().toString("dd.MM.yyyy")
            kilit_durumu = self.lock_combo.currentText()
            kilit_tarihi = self.lock_datetime_input.dateTime().toString("dd.MM.yyyy HH:mm") if kilit_durumu == "EVET" else ""
            
            self.save_btn.setText("⏳ Güncelleniyor... Lütfen Bekle")
            QApplication.processEvents()
            
            mem_id = self.editing_memory_data['ID']
            basarili_mi, mesaj = self.api.edit_memory(
                mem_id, self.editing_memory_data, self.selected_file_path, 
                not_metni, photo_date, kilit_durumu, kilit_tarihi,
                self.selected_music_path, self.selected_album_cover_path
            )
            
            if basarili_mi:
                self.save_btn.setText("✅ Başarıyla Güncellendi!")
                self.memories = self.api.get_all_memories()
                self.update_ui_with_memory()
                QTimer.singleShot(1500, self.open_memory_list)
            else:
                self.save_btn.setText("❌ Güncelleme Hatası!")
                self.note_scroll_timer.stop()

    