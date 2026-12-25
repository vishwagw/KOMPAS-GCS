"""Regression tests for stale video feed detection (issue #56)."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))

from config.settings import ConfigError, DEFAULT_CONFIG, load_config  # noqa: E402
from gui.video_window import (  # noqa: E402
    VideoWindow,
    draw_no_signal_banner,
    is_feed_stale,
)


class FeedStalenessTests(unittest.TestCase):
    def test_recent_frame_is_not_stale(self):
        self.assertFalse(is_feed_stale(100.0, 100.5, 1.0))
        self.assertFalse(is_feed_stale(100.0, 101.0, 1.0))

    def test_frame_older_than_timeout_is_stale(self):
        self.assertTrue(is_feed_stale(100.0, 101.01, 1.0))
        self.assertTrue(is_feed_stale(100.0, 102.0, 0.5))

    def test_missing_frame_timestamp_is_stale(self):
        self.assertTrue(is_feed_stale(0, 100.0, 1.0))
        self.assertTrue(is_feed_stale(0.0, 100.0, 1.0))
        self.assertTrue(is_feed_stale(None, 100.0, 1.0))


class NoSignalBannerTests(unittest.TestCase):
    def test_banner_dims_and_marks_frame_without_mutating_input(self):
        frame = np.full((240, 320, 3), 180, dtype=np.uint8)
        original = frame.copy()

        shown = draw_no_signal_banner(frame, 2.4)

        self.assertIsNot(shown, frame)
        self.assertEqual(shown.shape, frame.shape)
        self.assertEqual(shown.dtype, frame.dtype)
        np.testing.assert_array_equal(frame, original)
        self.assertFalse(np.array_equal(shown, frame))
        # The stale picture is dimmed, not just covered in the middle.
        self.assertLess(int(shown[0, 0].mean()), int(frame[0, 0].mean()))

    def test_banner_handles_small_frames(self):
        frame = np.zeros((32, 40, 3), dtype=np.uint8)

        shown = draw_no_signal_banner(frame, 1.0)

        self.assertEqual(shown.shape, frame.shape)
        self.assertFalse(np.array_equal(shown, frame))


class NoSignalConfigTests(unittest.TestCase):
    def _write_config(self, tmp: str, content: str) -> Path:
        path = Path(tmp) / "drone_config.yaml"
        path.write_text(content, encoding="utf-8")
        return path

    def test_default_timeout_is_one_second(self):
        self.assertEqual(DEFAULT_CONFIG["video"]["no_signal_timeout_s"], 1.0)

    def test_timeout_can_be_overridden(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = self._write_config(tmp, "video:\n  no_signal_timeout_s: 2.5\n")
            self.assertEqual(load_config(path)["video"]["no_signal_timeout_s"], 2.5)

    def test_invalid_timeout_is_rejected(self):
        for bad in (0, -1, 0.05, 61, True, '"1.0"'):
            with self.subTest(bad=bad), tempfile.TemporaryDirectory() as tmp:
                path = self._write_config(
                    tmp, f"video:\n  no_signal_timeout_s: {bad}\n")
                with self.assertRaises(ConfigError):
                    load_config(path)


class _FakeStream:
    def __init__(self, frame, last_frame_time):
        self.is_streaming = True
        self.frame = frame
        self.last_frame_time = last_frame_time

    def get_latest_frame(self):
        return self.frame

    def get_stream_stats(self):
        return {"is_streaming": self.is_streaming}


class DisplayLoopStalenessTests(unittest.TestCase):
    def _make_window(self) -> VideoWindow:
        win = VideoWindow(parent=None, config={
            "hud": {"enable_hud": False},
            "video": {"no_signal_timeout_s": 1.0},
        })
        win.video_window = MagicMock()
        win.update_video_display = MagicMock()
        win.status_var = MagicMock()
        win.fps_var = MagicMock()
        win.last_fps_update = 100.0
        return win

    def test_stale_feed_draws_banner_and_reports_no_signal(self):
        win = self._make_window()
        frame = np.full((240, 320, 3), 150, dtype=np.uint8)
        win.video_stream = _FakeStream(frame, last_frame_time=100.0)
        win._stream_started_at = 100.0
        win.display_active = True

        sleeps = {"count": 0}

        def stop_after_two_sleeps(_seconds):
            sleeps["count"] += 1
            if sleeps["count"] >= 2:
                win.display_active = False

        # The display loop (and logging inside it) may call time.time() more
        # than once per iteration, so derive the clock from the sleep count
        # instead of exhausting a fixed side_effect list.
        def fake_time():
            return 100.5 if sleeps["count"] == 0 else 101.5

        with patch("gui.video_window.time.time", side_effect=fake_time), \
                patch("gui.video_window.time.sleep", side_effect=stop_after_two_sleeps):
            win._display_loop()

        self.assertEqual(win.update_video_display.call_count, 2)
        first_shown = win.update_video_display.call_args_list[0].args[0]
        second_shown = win.update_video_display.call_args_list[1].args[0]
        self.assertTrue(np.array_equal(first_shown, frame))
        self.assertFalse(np.array_equal(second_shown, frame))
        self.assertTrue(win._no_signal_active)
        self.assertEqual(win.display_fps, 0)

        win._update_status()
        win.status_var.set.assert_called_with("Video: no signal")
        win.fps_var.set.assert_called_with("FPS: 0")

    def test_fresh_frame_clears_no_signal_state(self):
        win = self._make_window()
        frame = np.full((120, 160, 3), 80, dtype=np.uint8)
        win.video_stream = _FakeStream(frame, last_frame_time=101.5)
        win._no_signal_active = True

        win._display_fresh_frame(frame, now=102.0)

        self.assertFalse(win._no_signal_active)
        shown = win.update_video_display.call_args.args[0]
        self.assertTrue(np.array_equal(shown, frame))
        win.video_window.after.assert_called_once_with(0, win._update_status)

    def test_no_signal_without_prior_frame_draws_banner_on_black_frame(self):
        win = self._make_window()

        win._display_no_signal(now=101.0, elapsed=1.0)

        shown = win.update_video_display.call_args.args[0]
        self.assertEqual(shown.shape, (win.display_height, win.display_width, 3))
        self.assertTrue(np.any(shown))


if __name__ == "__main__":
    unittest.main()
