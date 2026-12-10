import math
import numpy as np
from scipy.signal import lfilter


EQ_FREQUENCIES = (60.0, 250.0, 1000.0, 4000.0, 12000.0)
EQ_LABELS = ("60 Hz", "250 Hz", "1 kHz", "4 kHz", "12 kHz")


def peaking_eq_coefficients(frequency, gain_db, sample_rate, q=1.0):
    """RBJ peaking-EQ biquad coefficients."""
    if abs(gain_db) < 0.025:
        return np.array([1.0, 0.0, 0.0]), np.array([1.0, 0.0, 0.0])

    frequency = min(max(10.0, frequency), sample_rate * 0.47)
    a = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * math.pi * frequency / sample_rate
    alpha = math.sin(w0) / (2.0 * q)
    cos_w0 = math.cos(w0)

    b0 = 1.0 + alpha * a
    b1 = -2.0 * cos_w0
    b2 = 1.0 - alpha * a
    a0 = 1.0 + alpha / a
    a1 = -2.0 * cos_w0
    a2 = 1.0 - alpha / a

    b = np.array([b0 / a0, b1 / a0, b2 / a0], dtype=np.float64)
    denom = np.array([1.0, a1 / a0, a2 / a0], dtype=np.float64)
    return b, denom


class AudioDSP:
    """Real-time equalizer and effects for interleaved float PCM blocks."""

    def __init__(self, sample_rate, channels):
        self.sample_rate = int(sample_rate)
        self.channels = int(channels)

        self.eq_target = np.zeros(5, dtype=np.float32)
        self.eq_current = np.zeros(5, dtype=np.float32)
        self.filter_states = [
            np.zeros((2, self.channels), dtype=np.float64) for _ in range(5)
        ]

        self.space = 0.0       # 0..100: short stereo ambience / delay
        self.warmth = 0.0      # 0..100: soft saturation
        self.width = 100.0     # 50..150: stereo side gain

        delay_samples = max(1, int(self.sample_rate * 0.145))
        self.delay_buffer = np.zeros((delay_samples, self.channels), dtype=np.float32)
        self.delay_cursor = 0

    def reset(self):
        for state in self.filter_states:
            state.fill(0.0)
        self.delay_buffer.fill(0.0)
        self.delay_cursor = 0

    def set_eq_band(self, index, value_db):
        if 0 <= int(index) < 5:
            self.eq_target[int(index)] = float(np.clip(value_db, -12.0, 12.0))

    def set_effect(self, name, value):
        if name == "space":
            self.space = float(np.clip(value, 0.0, 100.0))
        elif name == "warmth":
            self.warmth = float(np.clip(value, 0.0, 100.0))
        elif name == "width":
            self.width = float(np.clip(value, 50.0, 150.0))

    def apply_settings(self, eq_values, effects):
        self.eq_target[:] = np.asarray(eq_values, dtype=np.float32)
        self.set_effect("space", effects.get("space", 0))
        self.set_effect("warmth", effects.get("warmth", 0))
        self.set_effect("width", effects.get("width", 100))

    def process(self, input_block):
        if input_block is None or len(input_block) == 0:
            return np.zeros((0, self.channels), dtype=np.float32)

        audio = np.asarray(input_block, dtype=np.float32).copy()

        # Smooth the parameter changes over several buffers, avoiding clicks.
        for band, frequency in enumerate(EQ_FREQUENCIES):
            current = float(self.eq_current[band])
            target = float(self.eq_target[band])
            current += (target - current) * 0.34
            self.eq_current[band] = current

            if abs(current) < 0.025:
                continue

            b, a = peaking_eq_coefficients(frequency, current, self.sample_rate, q=1.0)
            filtered, state = lfilter(
                b, a, audio, axis=0, zi=self.filter_states[band]
            )
            self.filter_states[band] = state
            audio = filtered.astype(np.float32, copy=False)

        # A compact, feedback-based room/echo effect.
        if self.space > 0.01:
            wet = self.space / 100.0
            feedback = 0.16 + wet * 0.22
            dry_gain = 1.0 - wet * 0.16
            wet_gain = wet * 0.52
            delay_len = self.delay_buffer.shape[0]
            for frame_index in range(audio.shape[0]):
                delayed = self.delay_buffer[self.delay_cursor].copy()
                dry = audio[frame_index].copy()
                audio[frame_index] = dry * dry_gain + delayed * wet_gain
                self.delay_buffer[self.delay_cursor] = dry + delayed * feedback
                self.delay_cursor += 1
                if self.delay_cursor >= delay_len:
                    self.delay_cursor = 0

        # Gentle analog-style saturation.
        if self.warmth > 0.01:
            amount = self.warmth / 100.0
            drive = 1.0 + amount * 3.2
            saturated = np.tanh(audio * drive) / math.tanh(drive)
            audio = audio * (1.0 - amount * 0.42) + saturated * (amount * 0.42)

        # Mid/side stereo width. Mono playback is left untouched.
        if self.channels >= 2 and abs(self.width - 100.0) > 0.1:
            mid = (audio[:, 0] + audio[:, 1]) * 0.5
            side = (audio[:, 0] - audio[:, 1]) * 0.5 * (self.width / 100.0)
            audio[:, 0] = mid + side
            audio[:, 1] = mid - side

        # Soft safety limiter; mostly transparent below peaks.
        over = np.abs(audio) > 0.94
        if np.any(over):
            audio[over] = np.sign(audio[over]) * (
                0.94 + 0.06 * np.tanh((np.abs(audio[over]) - 0.94) / 0.06)
            )

        return np.clip(audio, -1.0, 1.0).astype(np.float32, copy=False)
