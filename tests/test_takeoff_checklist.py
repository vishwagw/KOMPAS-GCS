#!/usr/bin/env python3
"""The checklist must not turn red while the drone climbs after takeoff (#1).

Pure unit tests: no tkinter window, no drone.
"""

import os
import sys
import time
import unittest
from unittest.mock import MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from gui.main_window import DroneControllerGUI  # noqa: E402
from utils.preflight import PreflightChecker  # noqa: E402

CONFIG = {'safety': {'min_battery_level': 20}}


class TestChecklistDuringTakeoff(unittest.TestCase):
    def _gui(self, *, altitude, flying=False, pending=False):
        gui = object.__new__(DroneControllerGUI)
        gui.is_connected = True
        gui.controller = MagicMock(is_flying=flying)
        gui.controller.last_telemetry_time = time.time()
        gui.controller.last_telemetry = {'battery': 90, 'pitch': 0, 'roll': 0,
                                         'temperature': 45, 'altitude': altitude}
        connection = MagicMock(is_connected=True, last_command_reply=time.time(), keepalive_interval=5.0)
        gui.preflight = PreflightChecker(gui.controller, connection, MagicMock(), CONFIG)
        gui.preflight_rows = {}
        gui.preflight_summary = MagicMock()
        gui.control_buttons = {'takeoff': MagicMock()}
        gui._takeoff_pending = pending
        return gui

    def _summary(self, gui):
        gui._refresh_preflight()
        return gui.preflight_summary.config.call_args.kwargs['text']

    def test_climbing_does_not_show_takeoff_blocked(self):
        gui = self._gui(altitude=76, pending=True)
        self.assertIn("Takeoff in progress", self._summary(gui))
        gui.control_buttons['takeoff'].config.assert_not_called()

    def test_airborne_after_the_command_returns(self):
        for pending in (True, False):
            with self.subTest(pending=pending):
                gui = self._gui(altitude=76, flying=True, pending=pending)
                self.assertIn("Airborne", self._summary(gui))

    def test_a_failing_check_still_blocks_takeoff(self):
        gui = self._gui(altitude=76)
        self.assertIn("TAKEOFF BLOCKED", self._summary(gui))
        gui.control_buttons['takeoff'].config.assert_called_with(state='disabled')


if __name__ == "__main__":
    unittest.main()
