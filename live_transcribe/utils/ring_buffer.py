from __future__ import annotations

from typing import Tuple
import numpy as np


class RingBuffer:
    def __init__(self, capacity_seconds: float, sample_rate: int):
        self.sample_rate = int(sample_rate)
        self.capacity = int(capacity_seconds * self.sample_rate)
        self.buffer = np.zeros(self.capacity, dtype=np.float32)
        self.write_pos = 0
        self.size = 0
        self.total_frames = 0

    def append(self, frames: np.ndarray) -> None:
        if frames.ndim == 2:
            # Mixdown to mono
            frames = frames.mean(axis=1)
        frames = frames.astype(np.float32, copy=False)
        n = len(frames)
        self.total_frames += n
        self.size = min(self.size + n, self.capacity)

        end = self.write_pos + n
        if end <= self.capacity:
            self.buffer[self.write_pos:end] = frames
        else:
            first = self.capacity - self.write_pos
            self.buffer[self.write_pos :] = frames[:first]
            self.buffer[: end - self.capacity] = frames[first:]
        self.write_pos = end % self.capacity

    def last_window(self, seconds: float) -> Tuple[np.ndarray, float]:
        frames = int(seconds * self.sample_rate)
        frames = min(frames, self.size)
        end_pos = self.write_pos
        start_pos = (end_pos - frames) % self.capacity
        if start_pos < end_pos:
            data = self.buffer[start_pos:end_pos].copy()
        else:
            data = np.concatenate((self.buffer[start_pos:], self.buffer[:end_pos])).copy()
        # Timeline start in seconds relative to stream start
        t_end = self.total_frames / self.sample_rate
        t_start = t_end - (len(data) / self.sample_rate)
        return data, t_start

