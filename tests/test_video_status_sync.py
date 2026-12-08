"""Tests for the main-window video status label staying in sync with the
camera window (issue #2).

The camera window's own Start/Stop button used to leave the main window's
"Video: Stopped" label untouched. The fix passes a callback into
VideoWindow that the main window uses to update its label.

The VideoWindow callback tests use a fake stream and need no display.
The integration test builds the real Tk GUI and needs a display — run
under xvfb (e.g. `xvfb-run -a python -m pytest tests/`).
"""

import copy
import os
import sys
import unittest
from unittest.mock import MagicMock

import pytest

needs_display = pytest.mark.skipif(
    sys.platform.startswith("linux") and not os.environ.get("DISPLAY"),
    reason="needs a display")

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from gui.video_window import VideoWindow


class FakeVideoStream:
    """Stand-in for VideoStream: start/stop flip is_streaming, no network."""

    def __init__(self, start_ok=True):
        self.is_streaming = False
        self._start_ok = start_ok

    def start_stream(self):
        self.is_streaming = self._start_ok
        return self._start_ok

    def stop_stream(self):
        self.is_streaming = False

    def get_latest_frame(self):
        return None


def _make_video_window(callback, stream):
    """VideoWindow with stubbed-out widgets (create_video_window not run)."""
    win = VideoWindow(parent=None, config={}, on_stream_state_change=callback)
    win.video_stream = stream
    win.video_btn = MagicMock()
    win.record_btn = MagicMock()
    win.snapshot_btn = MagicMock()
    win.status_var = MagicMock()
    win.fps_var = MagicMock()
    return win


class VideoWindowCallbackTests(unittest.TestCase):
    def test_start_notifies_true_and_stop_notifies_false(self):
        seen = []
        win = _make_video_window(seen.append, FakeVideoStream())
        win.start_video_stream()
        win.stop_video_stream()
        self.assertEqual(seen, [True, False])

    def test_failed_start_notifies_false(self):
        seen = []
        win = _make_video_window(seen.append, FakeVideoStream(start_ok=False))
        win.start_video_stream()
        self.assertEqual(seen, [False])
        win.status_var.set.assert_called_with("Video: Failed to start")

    def test_no_callback_is_a_noop(self):
        win = _make_video_window(None, FakeVideoStream())
        win.start_video_stream()  # must not raise without a listener
        win.stop_video_stream()

    def test_failing_callback_does_not_break_start_or_stop(self):
        def boom(_streaming):
            raise RuntimeError("listener blew up")

        win = _make_video_window(boom, FakeVideoStream())
        win.start_video_stream()
        self.assertTrue(win.video_stream.is_streaming)
        win.stop_video_stream()
        self.assertFalse(win.video_stream.is_streaming)


@needs_display
class MainWindowVideoStatusTests(unittest.TestCase):
    """End to end through the real GUI: camera-window button -> main label."""

    def setUp(self):
        from config.settings import DEFAULT_CONFIG
        from gui.main_window import DroneControllerGUI

        self.gui = DroneControllerGUI(copy.deepcopy(DEFAULT_CONFIG))
        self.addCleanup(self._destroy_gui)

    def _destroy_gui(self):
        try:
            self.gui.root.destroy()
        except Exception:
            pass

    def test_camera_window_start_updates_main_label(self):
        self.gui.open_video_window()
        video_window = self.gui.video_window
        self.assertIsNotNone(video_window)
        self.assertEqual(self.gui.video_status_var.get(), "Video: Stopped")

        # Swap in a fake stream: no drone/network, only the wiring is real.
        video_window.video_stream = FakeVideoStream()

        video_window.start_video_stream()
        self.assertEqual(self.gui.video_status_var.get(), "Video: Active with HUD")

        video_window.stop_video_stream()
        self.assertEqual(self.gui.video_status_var.get(), "Video: Stopped")

    def test_closing_camera_window_resets_main_label(self):
        self.gui.open_video_window()
        video_window = self.gui.video_window
        video_window.video_stream = FakeVideoStream()
        video_window.start_video_stream()
        self.assertEqual(self.gui.video_status_var.get(), "Video: Active with HUD")

        self.gui.toggle_video_window()  # closes the camera window
        self.assertEqual(self.gui.video_status_var.get(), "Video: Stopped")


if __name__ == "__main__":
    unittest.main()
