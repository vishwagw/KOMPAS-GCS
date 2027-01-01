#!/usr/bin/env python3
"""Quitting the main window while recording must finalize the video (#54).

Pure unit tests: no tkinter window, no drone. The GUI object is built without
__init__; fakes stand in for the logger, connection, safety monitor and video
window.
"""

import os
import sys
import unittest
from unittest.mock import MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

# The tests build the GUI object without __init__ and never create a window,
# but the module imports tkinter and the video pipeline at load time; stub
# them where unavailable (CI installs them; headless dev machines may not).
for _mod in ("tkinter", "cv2", "av", "numpy", "PIL", "serial", "pygame"):
    try:
        __import__(_mod)
    except ImportError:
        sys.modules.setdefault(_mod, MagicMock())

from gui.main_window import DroneControllerGUI  # noqa: E402


def _gui(video_window=None):
    gui = object.__new__(DroneControllerGUI)
    gui.logger = MagicMock()
    gui.log_message = MagicMock()
    gui.telemetry_logger = MagicMock()
    gui.connection = MagicMock()
    gui.safety = MagicMock()
    gui.video_window = video_window
    gui._shutdown_logger_done = False
    gui._shutdown_connection_done = False
    gui._shutdown_safety_done = False
    gui._shutdown_video_done = False
    gui._shutdown_complete = False
    return gui


class TestShutdownClosesVideo(unittest.TestCase):
    def test_app_shutdown_closes_video_window(self):
        video = MagicMock()
        gui = _gui(video_window=video)

        gui._app_shutdown()

        video.close_video_window.assert_called_once_with()
        gui.telemetry_logger.stop_logging.assert_called_once_with()
        gui.connection.disconnect.assert_called_once_with()
        gui.safety.stop_monitoring.assert_called_once_with()
        self.assertTrue(gui._shutdown_complete)

    def test_video_close_failure_does_not_stop_other_steps(self):
        video = MagicMock()
        video.close_video_window.side_effect = RuntimeError("window already gone")
        gui = _gui(video_window=video)

        gui._app_shutdown()

        gui.telemetry_logger.stop_logging.assert_called_once_with()
        gui.connection.disconnect.assert_called_once_with()
        gui.safety.stop_monitoring.assert_called_once_with()
        # The failure is logged and the operation retried next time, so the
        # overall shutdown is not marked complete.
        gui.logger.error.assert_called_once()
        self.assertFalse(gui._shutdown_complete)

    def test_no_video_window_is_a_no_op(self):
        gui = _gui(video_window=None)

        gui._app_shutdown()

        self.assertTrue(gui._shutdown_complete)

    def test_shutdown_is_idempotent(self):
        video = MagicMock()
        gui = _gui(video_window=video)

        gui._app_shutdown()
        gui._app_shutdown()

        video.close_video_window.assert_called_once_with()
        self.assertTrue(gui._shutdown_complete)


if __name__ == "__main__":
    unittest.main()
