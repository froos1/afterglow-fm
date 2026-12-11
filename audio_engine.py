import math
import numpy as np
import av

from PySide6.QtCore import QObject, QIODevice, QTimer, Signal
from PySide6.QtMultimedia import QAudioFormat, QAudioSink, QMediaDevices, QtAudio

from dsp import AudioDSP


class ProcessedAudioDevice(QIODevice):
    """Pull-mode PCM device. QAudioSink reads blocks after DSP processing."""
    audioChunk = Signal(object, int)

    def __init__(self, samples, dsp, audio_format, sample_rate, parent=None, start_frame=0):
        super().__init__(parent)
        self.samples = samples
        self.dsp = dsp
        self.audio_format = audio_format
        self.sample_rate = int(sample_rate)
        self.channels = int(audio_format.channelCount())
        self.cursor = max(0, min(int(start_frame), len(samples)))
        self.start_frame = self.cursor
        self.bytes_per_sample = self._bytes_per_sample(audio_format.sampleFormat())
        self.bytes_per_frame = self.bytes_per_sample * self.channels
        self.open(QIODevice.OpenModeFlag.ReadOnly)

    @staticmethod
    def _bytes_per_sample(sample_format):
        if sample_format == QAudioFormat.SampleFormat.UInt8:
            return 1
        if sample_format == QAudioFormat.SampleFormat.Int16:
            return 2
        if sample_format in (
            QAudioFormat.SampleFormat.Int32,
            QAudioFormat.SampleFormat.Float,
        ):
            return 4
        raise RuntimeError(f"Unsupported audio output sample format: {sample_format}")

    def isSequential(self):
        return True

    def bytesAvailable(self):
        remaining = max(0, len(self.samples) - self.cursor) * self.bytes_per_frame
        return int(remaining) + super().bytesAvailable()

    def readData(self, maxlen):
        if maxlen <= 0 or self.cursor >= len(self.samples):
            return b""

        requested_frames = max(1, int(maxlen) // self.bytes_per_frame)
        end = min(len(self.samples), self.cursor + requested_frames)
        block = self.samples[self.cursor:end]
        self.cursor = end

        processed = self.dsp.process(block)
        self.audioChunk.emit(processed.copy(), self.sample_rate)

        fmt = self.audio_format.sampleFormat()
        if fmt == QAudioFormat.SampleFormat.Float:
            pcm = np.asarray(processed, dtype="<f4")
        elif fmt == QAudioFormat.SampleFormat.Int16:
            pcm = np.asarray(np.clip(processed, -1.0, 1.0) * 32767.0, dtype="<i2")
        elif fmt == QAudioFormat.SampleFormat.Int32:
            pcm = np.asarray(np.clip(processed, -1.0, 1.0) * 2147483647.0, dtype="<i4")
        elif fmt == QAudioFormat.SampleFormat.UInt8:
            pcm = np.asarray(np.clip(processed * 127.5 + 127.5, 0, 255), dtype=np.uint8)
        else:
            return b""
        return pcm.tobytes()


class AudioEngine(QObject):
    positionChanged = Signal(int)
    durationChanged = Signal(int)
    stateChanged = Signal(bool)
    finished = Signal()
    errorOccurred = Signal(str)
    audioChunk = Signal(object, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.output_device = QMediaDevices.defaultAudioOutput()
        self.audio_format = None
        self.sample_rate = 44100
        self.channels = 2

        self.samples = np.zeros((0, 2), dtype=np.float32)
        self.duration_ms = 0
        self.base_position_ms = 0
        self.current_path = ""
        self.dsp = None
        self.eq_values = np.zeros(5, dtype=np.float32)
        self.effect_values = {"space": 0.0, "warmth": 0.0, "width": 100.0}

        self.sink = None
        self.stream_device = None
        self._playing = False
        self._paused = False
        self._loaded = False
        self._volume = 0.72
        self._sink_start_processed_us = 0
        self._completion_emitted = False

        self.position_timer = QTimer(self)
        self.position_timer.timeout.connect(self._emit_position)
        self.position_timer.start(100)

    @property
    def has_track(self):
        return self._loaded and len(self.samples) > 0

    @property
    def is_playing(self):
        return self._playing

    @property
    def is_paused(self):
        return self._paused

    def _choose_format(self, source_rate):
        device = self.output_device
        preferred = device.preferredFormat()

        rates = []
        for rate in (int(source_rate), 48000, 44100, 96000):
            if rate > 0 and rate not in rates:
                rates.append(rate)

        candidates = []
        for rate in rates:
            for channels in (2, 1):
                for sample_format in (
                    QAudioFormat.SampleFormat.Float,
                    QAudioFormat.SampleFormat.Int16,
                ):
                    fmt = QAudioFormat()
                    fmt.setSampleRate(rate)
                    fmt.setChannelCount(channels)
                    fmt.setSampleFormat(sample_format)
                    candidates.append(fmt)

        for fmt in candidates:
            try:
                if device.isFormatSupported(fmt):
                    return fmt
            except Exception:
                break

        if preferred.isValid():
            # Prefer standard stereo at the device rate if the backend supports it.
            for channels in (2, 1):
                fmt = QAudioFormat()
                fmt.setSampleRate(preferred.sampleRate())
                fmt.setChannelCount(channels)
                fmt.setSampleFormat(QAudioFormat.SampleFormat.Float)
                if device.isFormatSupported(fmt):
                    return fmt
            return preferred

        raise RuntimeError("No compatible audio output format was found.")

    @staticmethod
    def _layout_for_channels(channels):
        layouts = {
            1: "mono",
            2: "stereo",
            3: "2.1",
            4: "quad",
            5: "4.1",
            6: "5.1",
            7: "6.1",
            8: "7.1",
        }
        if channels not in layouts:
            raise RuntimeError(
                f"This output device reports {channels} channels; use a stereo or mono output device."
            )
        return layouts[channels]

    @staticmethod
    def _collect_resampled_frames(frames, output_channels, chunks):
        for frame in frames or []:
            array = frame.to_ndarray()
            if array.ndim == 1:
                array = array.reshape(output_channels, -1)
            if array.shape[0] != output_channels and array.shape[-1] == output_channels:
                array = array.T
            if array.shape[0] != output_channels:
                raise RuntimeError("The decoder returned an unexpected channel layout.")
            chunks.append(np.asarray(array.T, dtype=np.float32).copy())

    def load(self, path):
        self.stop()
        try:
            with av.open(path) as container:
                audio_streams = [stream for stream in container.streams if stream.type == "audio"]
                if not audio_streams:
                    raise RuntimeError("This file does not contain an audio track.")

                stream = audio_streams[0]
                source_rate = int(stream.rate or 44100)
                self.audio_format = self._choose_format(source_rate)
                self.sample_rate = int(self.audio_format.sampleRate())
                self.channels = int(self.audio_format.channelCount())
                layout = self._layout_for_channels(self.channels)

                resampler = av.AudioResampler(
                    format="fltp",
                    layout=layout,
                    rate=self.sample_rate,
                )
                decoded_chunks = []

                for frame in container.decode(audio=stream.index):
                    converted = resampler.resample(frame)
                    self._collect_resampled_frames(converted, self.channels, decoded_chunks)

                flushed = resampler.resample(None)
                self._collect_resampled_frames(flushed, self.channels, decoded_chunks)

            if not decoded_chunks:
                raise RuntimeError("The audio file decoded, but no playable samples were found.")

            self.samples = np.ascontiguousarray(
                np.concatenate(decoded_chunks, axis=0), dtype=np.float32
            )
            self.dsp = AudioDSP(self.sample_rate, self.channels)
            self.dsp.apply_settings(self.eq_values, self.effect_values)
            self.duration_ms = int(len(self.samples) * 1000 / self.sample_rate)
            self.base_position_ms = 0
            self.current_path = str(path)
            self._loaded = True
            self._paused = False
            self._playing = False
            self._completion_emitted = False
            self.durationChanged.emit(self.duration_ms)
            self.positionChanged.emit(0)
        except Exception as exc:
            self._loaded = False
            self.samples = np.zeros((0, 2), dtype=np.float32)
            message = str(exc)
            self.errorOccurred.emit(message)
            raise RuntimeError(message) from exc

    def _make_sink_and_stream(self, start_frame):
        if self.sink is not None:
            self.sink.stop()
            self.sink.deleteLater()
            self.sink = None
        if self.stream_device is not None:
            self.stream_device.close()
            self.stream_device.deleteLater()
            self.stream_device = None

        self.stream_device = ProcessedAudioDevice(
            self.samples,
            self.dsp,
            self.audio_format,
            self.sample_rate,
            self,
            start_frame,
        )
        self.stream_device.audioChunk.connect(self.audioChunk)

        self.sink = QAudioSink(self.output_device, self.audio_format, self)
        self.sink.setVolume(self._volume)
        self.sink.setBufferSize(max(16384, self.sample_rate * self.channels // 3))
        self.sink.stateChanged.connect(self._on_sink_state)

    def play(self):
        if not self.has_track:
            return

        if self._paused and self.sink is not None:
            self._sink_start_processed_us = self.sink.processedUSecs()
            self.sink.resume()
            self._paused = False
            self._playing = True
            self.stateChanged.emit(True)
            return

        start_frame = int(self.base_position_ms * self.sample_rate / 1000)
        if start_frame >= len(self.samples):
            start_frame = 0
            self.base_position_ms = 0

        try:
            self._make_sink_and_stream(start_frame)
            self._completion_emitted = False
            self._playing = True
            self._paused = False
            self._sink_start_processed_us = 0
            self.sink.start(self.stream_device)
            if self.sink.error() != QtAudio.NoError:
                raise RuntimeError(f"Audio output error: {self.sink.error()}")
            self.stateChanged.emit(True)
        except Exception as exc:
            self._playing = False
            self._paused = False
            self.errorOccurred.emit(str(exc))
            raise

    def pause(self):
        if not self._playing or self.sink is None:
            return
        self.base_position_ms = self.position()
        self.sink.suspend()
        self._playing = False
        self._paused = True
        self.stateChanged.emit(False)
        self.positionChanged.emit(self.base_position_ms)

    def stop(self):
        was_active = self._playing or self._paused
        self._playing = False
        self._paused = False
        self._completion_emitted = True
        if self.sink is not None:
            self.sink.stop()
            self.sink.deleteLater()
            self.sink = None
        if self.stream_device is not None:
            self.stream_device.close()
            self.stream_device.deleteLater()
            self.stream_device = None
        self.base_position_ms = 0
        if was_active:
            self.stateChanged.emit(False)
        self.positionChanged.emit(0)

    def position(self):
        if self._playing and self.sink is not None:
            elapsed_us = max(0, self.sink.processedUSecs() - self._sink_start_processed_us)
            return min(self.duration_ms, self.base_position_ms + int(elapsed_us / 1000))
        return min(self.duration_ms, max(0, int(self.base_position_ms)))

    def setPosition(self, milliseconds):
        if not self.has_track:
            return
        target = max(0, min(int(milliseconds), self.duration_ms))
        was_playing = self._playing
        was_paused = self._paused

        self._playing = False
        self._paused = False
        if self.sink is not None:
            self.sink.stop()
            self.sink.deleteLater()
            self.sink = None
        if self.stream_device is not None:
            self.stream_device.close()
            self.stream_device.deleteLater()
            self.stream_device = None

        self.base_position_ms = target
        self._completion_emitted = False
        self.dsp.reset()
        self.positionChanged.emit(target)

        if was_playing or was_paused:
            self._make_sink_and_stream(int(target * self.sample_rate / 1000))
            self._playing = was_playing
            self._paused = was_paused
            self._sink_start_processed_us = 0
            self.sink.start(self.stream_device)
            if was_paused:
                self.sink.suspend()
            self.stateChanged.emit(was_playing)

    def set_volume(self, value):
        self._volume = float(np.clip(value, 0.0, 1.0))
        if self.sink is not None:
            self.sink.setVolume(self._volume)

    def set_eq_band(self, index, value):
        if 0 <= int(index) < 5:
            self.eq_values[int(index)] = float(np.clip(value, -12.0, 12.0))
            if self.dsp is not None:
                self.dsp.set_eq_band(index, value)

    def set_effect(self, name, value):
        if name in self.effect_values:
            limits = (50.0, 150.0) if name == "width" else (0.0, 100.0)
            self.effect_values[name] = float(np.clip(value, *limits))
            if self.dsp is not None:
                self.dsp.set_effect(name, value)

    def apply_preset(self, eq_values, effects):
        self.eq_values[:] = np.asarray(eq_values, dtype=np.float32)
        for key in self.effect_values:
            if key in effects:
                limits = (50.0, 150.0) if key == "width" else (0.0, 100.0)
                self.effect_values[key] = float(np.clip(effects[key], *limits))
        if self.dsp is not None:
            self.dsp.apply_settings(self.eq_values, self.effect_values)

    def _emit_position(self):
        if self._playing:
            self.positionChanged.emit(self.position())
            self._check_end_of_track()

    def _on_sink_state(self, state):
        # Some Windows audio backends emit IdleState only after the final
        # QIODevice block is consumed. The timer poll below is a fallback for
        # devices that don't deliver a reliable stateChanged transition.
        if self._playing and state in (QtAudio.IdleState, QtAudio.StoppedState):
            self._check_end_of_track()

    def _check_end_of_track(self):
        if self._completion_emitted or not self._playing:
            return
        if self.sink is None or self.stream_device is None:
            return
        if self.stream_device.cursor < len(self.samples):
            return

        # The stream has supplied every decoded sample. Normally QAudioSink
        # transitions to IdleState after draining its output buffer. Some
        # Windows backends do not deliver that transition consistently, so
        # also watch processedUSecs() as a small end-of-stream fallback.
        sink_state = self.sink.state()
        drained = sink_state in (QtAudio.IdleState, QtAudio.StoppedState)

        expected_us = int(
            max(0, len(self.samples) - self.stream_device.start_frame)
            * 1_000_000
            / max(1, self.sample_rate)
        )
        processed_us = max(0, int(self.sink.processedUSecs()))
        time_reached_end = (
            expected_us > 100_000
            and processed_us >= expected_us - 20_000
        )

        if not (drained or time_reached_end):
            return
        if self.sink.error() != QtAudio.NoError:
            return

        self._completion_emitted = True
        self._playing = False
        self._paused = False
        self.base_position_ms = self.duration_ms
        self.positionChanged.emit(self.duration_ms)
        self.stateChanged.emit(False)
        self.finished.emit()

    def close(self):
        self.stop()
