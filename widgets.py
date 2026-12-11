import math
import random
from pathlib import Path
import numpy as np

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPen, QFont, QRadialGradient, QPixmap
from PySide6.QtWidgets import QWidget
from PySide6.QtMultimedia import QAudioFormat




class SunsetScene(QWidget):
    """Customizable banner image with selectable motion, VHS and glitch effects."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.phase = 0.0
        self.flicker_alpha = 1.0
        self.jitter_x = 0
        self.glitch_tick = 0
        self.animation = "none"
        self.speed = 45
        self.intensity = 35
        self.fit_mode = "fill"
        self.scanlines = True

        self.default_image_path = str(
            Path(__file__).resolve().parent / "assets" / "los_angeles_night.jpg"
        )
        self.image_path = self.default_image_path
        self.background = QPixmap(self.image_path)
        # Keep the banner image available in settings, but do not paint it in the sidebar footer.
        self.display_background = False

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.animate)
        self.timer.setInterval(45)
        self.timer.start()

        self.setMinimumHeight(190)
        self.setAutoFillBackground(False)

    def set_image(self, path):
        pixmap = QPixmap(str(path)) if path else QPixmap()
        if pixmap.isNull():
            return False
        self.background = pixmap
        self.image_path = str(path)
        self.update()
        return True

    def set_animation(self, animation):
        valid = {"none", "zoom", "pan", "flicker", "glitch"}
        self.animation = animation if animation in valid else "none"
        self.phase = 0.0
        self.update()

    def set_speed(self, value):
        self.speed = max(1, min(100, int(value)))
        self.update()

    def set_intensity(self, value):
        self.intensity = max(0, min(100, int(value)))
        self.update()

    def set_fit_mode(self, mode):
        self.fit_mode = "fit" if mode == "fit" else "fill"
        self.update()

    def set_scanlines(self, enabled):
        self.scanlines = bool(enabled)
        self.update()

    def animate(self):
        if self.animation == "none":
            return

        self.phase += 0.006 + (self.speed / 100.0) * 0.035
        self.glitch_tick = random.randint(0, 20)

        if self.animation == "flicker":
            strength = self.intensity / 100.0
            low = 1.0 - 0.17 * strength
            high = 1.0
            self.flicker_alpha = random.uniform(low, high)
        else:
            self.flicker_alpha = 1.0

        if self.animation == "glitch" and self.glitch_tick in (0, 1, 2):
            self.jitter_x = random.randint(-1, 1) * max(1, int(self.intensity / 20))
        else:
            self.jitter_x = 0

        self.update()

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        if w < 1 or h < 1:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor("#100d17"))

        if self.display_background and not self.background.isNull():
            source_w = self.background.width()
            source_h = self.background.height()
            if source_w > 0 and source_h > 0:
                if self.fit_mode == "fit":
                    base_scale = min(w / source_w, h / source_h)
                else:
                    base_scale = max(w / source_w, h / source_h)

                intensity = self.intensity / 100.0
                zoom = 1.0
                pan_x = 0.0
                pan_y = 0.0

                if self.animation == "zoom":
                    zoom += (0.01 + 0.075 * intensity) * (0.5 - 0.5 * math.cos(self.phase))
                elif self.animation == "pan":
                    pan_x = math.sin(self.phase) * (0.13 * intensity) * w
                    pan_y = math.sin(self.phase * 0.43) * (0.025 * intensity) * h

                scale = base_scale * zoom
                scaled_w = max(1, int(source_w * scale))
                scaled_h = max(1, int(source_h * scale))
                scaled = self.background.scaled(
                    scaled_w, scaled_h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation
                )

                draw_x = int((w - scaled_w) / 2 + pan_x + self.jitter_x)
                draw_y = int((h - scaled_h) / 2 + pan_y)
                painter.save()
                painter.setClipRect(self.rect())
                painter.setOpacity(self.flicker_alpha)
                painter.drawPixmap(draw_x, draw_y, scaled)

                if self.animation == "glitch" and self.glitch_tick in (0, 1, 2):
                    stripe_y = random.randint(0, max(0, h - 12))
                    stripe_h = random.randint(3, max(4, int(8 + 22 * intensity)))
                    painter.setOpacity(0.45 * intensity)
                    painter.drawPixmap(
                        self.jitter_x + random.randint(-8, 8),
                        stripe_y,
                        scaled
                    )
                    painter.setPen(Qt.NoPen)
                    painter.setBrush(QColor(192, 76, 127, int(35 + 65 * intensity)))
                    painter.drawRect(0, stripe_y, w, stripe_h)

                painter.restore()

        # A subtle plum veil makes custom images harmonize with the darker UI.
        painter.fillRect(self.rect(), QColor(20, 9, 28, 27))

        if self.scanlines:
            painter.setPen(QPen(QColor(7, 4, 13, 30), 1))
            for y in range(0, h, 5):
                painter.drawLine(0, y, w, y)

        # No title or location text is drawn over the selected image.
        painter.end()


class VhsVisualizer(QWidget):
    """
    Real-time spectrum bars. QMediaPlayer's decoded PCM buffers are converted
    to mono, transformed with an FFT, and grouped into logarithmic frequency bands.
    """
    BAR_COUNT = 18

    def __init__(self, parent=None):
        super().__init__(parent)
        self.playing = False
        self.current_levels = np.zeros(self.BAR_COUNT, dtype=np.float32)
        self.target_levels = np.zeros(self.BAR_COUNT, dtype=np.float32)
        self.peak_levels = np.zeros(self.BAR_COUNT, dtype=np.float32)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.start(30)
        self.setMinimumSize(138, 48)

    def set_playing(self, playing):
        self.playing = bool(playing)
        if not self.playing:
            self.target_levels[:] = 0
        self.update()

    def reset_spectrum(self):
        self.target_levels[:] = 0
        self.current_levels[:] = 0
        self.peak_levels[:] = 0
        self.update()

    def push_audio_buffer(self, buffer):
        """Slot for QAudioBufferOutput.audioBufferReceived."""
        try:
            if not buffer.isValid() or buffer.frameCount() <= 0:
                self.target_levels[:] = 0
                return

            audio_format = buffer.format()
            channels = max(1, audio_format.channelCount())
            sample_format = audio_format.sampleFormat()

            dtype_by_format = {
                QAudioFormat.SampleFormat.UInt8: np.uint8,
                QAudioFormat.SampleFormat.Int16: np.int16,
                QAudioFormat.SampleFormat.Int32: np.int32,
                QAudioFormat.SampleFormat.Float: np.float32,
            }
            dtype = dtype_by_format.get(sample_format)
            if dtype is None:
                return

            raw_data = buffer.constData()
            samples = np.frombuffer(raw_data, dtype=dtype)
            if samples.size < channels * 32:
                return

            usable = samples.size - (samples.size % channels)
            samples = samples[:usable].reshape(-1, channels).astype(np.float32)

            if sample_format == QAudioFormat.SampleFormat.UInt8:
                samples = (samples - 128.0) / 128.0
            elif sample_format == QAudioFormat.SampleFormat.Int16:
                samples /= 32768.0
            elif sample_format == QAudioFormat.SampleFormat.Int32:
                samples /= 2147483648.0

            mono = np.mean(samples, axis=1)
            mono -= np.mean(mono)
            if mono.size < 32:
                return

            self.target_levels = self._make_frequency_bands(
                mono, max(8000, audio_format.sampleRate())
            )
        except (ValueError, TypeError, BufferError, RuntimeError):
            # An unsupported/empty decoder buffer should not interrupt playback.
            return

    def push_pcm_samples(self, samples, sample_rate):
        """Consume processed float PCM from the DSP playback stream."""
        try:
            values = np.asarray(samples, dtype=np.float32)
            if values.ndim == 1:
                mono = values
            elif values.ndim == 2 and values.shape[0] > 0:
                mono = np.mean(values, axis=1)
            else:
                return
            if mono.size < 32:
                return
            mono = mono - np.mean(mono)
            self.target_levels = self._make_frequency_bands(
                mono, max(8000, int(sample_rate))
            )
        except (ValueError, TypeError, RuntimeError):
            return

    def _make_frequency_bands(self, mono, sample_rate):
        count = mono.size
        window = np.hanning(count).astype(np.float32)
        spectrum = np.abs(np.fft.rfft(mono * window))
        spectrum /= max(1.0, float(np.sum(window)) / 2.0)

        nyquist = sample_rate / 2.0
        upper_frequency = min(16000.0, nyquist * 0.94)
        lower_frequency = min(55.0, upper_frequency / 4.0)
        edges = np.geomspace(lower_frequency, upper_frequency, self.BAR_COUNT + 1)
        hz_per_bin = sample_rate / count

        levels = np.zeros(self.BAR_COUNT, dtype=np.float32)
        for band in range(self.BAR_COUNT):
            left = max(1, int(edges[band] / hz_per_bin))
            right = max(left + 1, int(edges[band + 1] / hz_per_bin))
            chunk = spectrum[left:min(right, spectrum.size)]

            if chunk.size == 0:
                index = min(max(left, 1), spectrum.size - 1)
                energy = float(spectrum[index])
            else:
                rms = float(np.sqrt(np.mean(chunk * chunk)))
                peak = float(np.percentile(chunk, 90))
                energy = 0.55 * peak + 0.45 * rms * 2.0

            # Gentle compression keeps both quiet passages and loud drops visible.
            levels[band] = np.clip((energy - 0.003) * 5.2, 0.0, 1.0) ** 0.72

        return levels

    def tick(self):
        # Fast attack, slower release: bars follow transients without flickering.
        attack = 0.58
        release = 0.22
        for index in range(self.BAR_COUNT):
            target = float(self.target_levels[index]) if self.playing else 0.0
            factor = attack if target > self.current_levels[index] else release
            self.current_levels[index] += (target - self.current_levels[index]) * factor

            if self.current_levels[index] > self.peak_levels[index]:
                self.peak_levels[index] = self.current_levels[index]
            else:
                self.peak_levels[index] = max(
                    self.current_levels[index],
                    self.peak_levels[index] - 0.018
                )
        self.update()

    def paintEvent(self, event):
        w, h = self.width(), self.height()
        if w < 1 or h < 1:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # Dark inset panel, similar to the reference screenshot.
        painter.setPen(QPen(QColor("#443448"), 1))
        painter.setBrush(QColor("#1b1724"))
        painter.drawRoundedRect(0, 0, w-1, h-1, 10, 10)

        count = self.BAR_COUNT
        side_padding = 9
        gap = 3
        usable_width = w - side_padding * 2 - gap * (count - 1)
        bar_width = max(2, usable_width // count)
        baseline = h - 7
        max_height = h - 14

        color_gradient = QLinearGradient(0, 0, w, 0)
        color_gradient.setColorAt(0.0, QColor("#b96580"))
        color_gradient.setColorAt(0.48, QColor("#9d657f"))
        color_gradient.setColorAt(1.0, QColor("#805c7c"))
        painter.setBrush(color_gradient)
        painter.setPen(Qt.NoPen)

        for index in range(count):
            level = float(self.current_levels[index])
            bar_height = max(2, int(2 + level * max_height))
            x = side_padding + index * (bar_width + gap)
            y = baseline - bar_height
            painter.drawRoundedRect(x, y, bar_width, bar_height, 2, 2)

            # Small peak marker gives the bars the cassette-deck look from the image.
            peak = float(self.peak_levels[index])
            peak_y = baseline - max(3, int(2 + peak * max_height))
            painter.setPen(QPen(QColor("#c99aa9"), 1))
            painter.drawLine(x, peak_y, x + bar_width, peak_y)
            painter.setPen(Qt.NoPen)

        painter.end()

class StiffRotaryKnob(QWidget):
    """
    Analog-style rotary control with deliberate drag friction:
    one detent per configurable vertical pixel distance.
    """
    valueChanged = Signal(int)

    def __init__(
        self, title, minimum, maximum, value=0, step=1,
        suffix="", pixels_per_step=7, parent=None
    ):
        super().__init__(parent)
        self.title = title
        self.minimum = int(minimum)
        self.maximum = int(maximum)
        self.value = int(value)
        self.step = max(1, int(step))
        self.suffix = suffix
        self.pixels_per_step = max(3, int(pixels_per_step))
        self._dragging = False
        self._last_y = 0.0
        self._drag_remainder = 0.0
        self.setFixedSize(78, 105)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setCursor(Qt.OpenHandCursor)
        self.setToolTip(
            f"{title}: drag vertically. The knob has deliberate resistance "
            f"({self.pixels_per_step} pixels per detent). Mouse wheel and arrow keys also work."
        )

    def setValue(self, value, emit_signal=True):
        new_value = int(round(value / self.step) * self.step)
        new_value = max(self.minimum, min(self.maximum, new_value))
        if new_value == self.value:
            self.update()
            return
        self.value = new_value
        self.update()
        if emit_signal:
            self.valueChanged.emit(self.value)

    def _format_value(self):
        if self.suffix == "dB":
            return f"{self.value:+d} dB"
        return f"{self.value}{self.suffix}"

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._dragging = True
            self._last_y = float(event.position().y())
            self._drag_remainder = 0.0
            self.setCursor(Qt.ClosedHandCursor)
            self.setFocus()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._dragging:
            current_y = float(event.position().y())
            delta = self._last_y - current_y
            self._last_y = current_y
            self._drag_remainder += delta
            detents = int(self._drag_remainder / self.pixels_per_step)
            if detents:
                self._drag_remainder -= detents * self.pixels_per_step
                self.setValue(self.value + detents * self.step)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self._dragging:
            self._dragging = False
            self._drag_remainder = 0.0
            self.setCursor(Qt.OpenHandCursor)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def wheelEvent(self, event):
        delta = event.angleDelta().y()
        if delta:
            self.setValue(self.value + (self.step if delta > 0 else -self.step))
            event.accept()
            return
        super().wheelEvent(event)

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Up, Qt.Key_Right):
            self.setValue(self.value + self.step)
            event.accept()
        elif event.key() in (Qt.Key_Down, Qt.Key_Left):
            self.setValue(self.value - self.step)
            event.accept()
        elif event.key() == Qt.Key_Home:
            self.setValue(self.minimum)
            event.accept()
        elif event.key() == Qt.Key_End:
            self.setValue(self.maximum)
            event.accept()
        else:
            super().keyPressEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        cx, cy = 39, 34
        radius = 25
        painter.setPen(QPen(QColor("#63485f"), 2))
        painter.setBrush(QColor("#17131f"))
        painter.drawEllipse(cx-radius-3, cy-radius-3, (radius+3)*2, (radius+3)*2)

        gradient = QRadialGradient(cx-8, cy-10, radius*1.7)
        gradient.setColorAt(0.0, QColor("#5b4b60"))
        gradient.setColorAt(0.58, QColor("#261d30"))
        gradient.setColorAt(1.0, QColor("#1d1828"))
        painter.setBrush(gradient)
        painter.setPen(QPen(QColor("#8d6a86"), 1))
        painter.drawEllipse(cx-radius, cy-radius, radius*2, radius*2)

        span = self.maximum - self.minimum
        norm = 0.0 if span == 0 else (self.value - self.minimum) / span
        start_angle = -135.0
        end_angle = 135.0
        for tick in range(11):
            angle = math.radians(start_angle + (end_angle-start_angle)*tick/10.0)
            inner = radius + 5
            outer = radius + (10 if tick % 5 == 0 else 7)
            x1 = cx + math.cos(angle) * inner
            y1 = cy + math.sin(angle) * inner
            x2 = cx + math.cos(angle) * outer
            y2 = cy + math.sin(angle) * outer
            painter.setPen(QPen(QColor("#a8798e" if tick/10.0 <= norm else "#6c536d"), 1.5))
            painter.drawLine(int(x1), int(y1), int(x2), int(y2))

        pointer_angle = math.radians(start_angle + (end_angle-start_angle)*norm)
        px = cx + math.cos(pointer_angle) * (radius-7)
        py = cy + math.sin(pointer_angle) * (radius-7)
        painter.setPen(QPen(QColor("#ffb0a5"), 3, Qt.SolidLine, Qt.RoundCap))
        painter.drawLine(cx, cy, int(px), int(py))
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#d1a2ae"))
        painter.drawEllipse(cx-3, cy-3, 6, 6)

        painter.setPen(QColor("#d7b4ca"))
        painter.setFont(QFont("Segoe UI", 8, QFont.Bold))
        painter.drawText(0, 72, self.width(), 13, Qt.AlignCenter, self.title.upper())
        painter.setPen(QColor("#b96580"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Bold))
        painter.drawText(0, 88, self.width(), 13, Qt.AlignCenter, self._format_value())
        painter.end()
