#!/usr/bin/env python3
"""Out-of-range telemetry values are dropped, valid edge values are kept (#59).

Pure unit tests: no drone. The parser and controller modules are imported with
the heavy video stack stubbed, since this machine has no display and no
opencv.
"""

import logging
import os
import sys
import unittest
from unittest.mock import MagicMock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

for _mod in ("cv2", "av", "numpy", "PIL", "serial", "pygame"):
    try:
        __import__(_mod)
    except ImportError:
        sys.modules.setdefault(_mod, MagicMock())

from utils.telemetry_parser import TelemetryParser  # noqa: E402
from control.drone_controller import DroneController  # noqa: E402


class TestRangeValidation(unittest.TestCase):
    def setUp(self):
        self.parser = TelemetryParser()

    def test_out_of_range_values_are_dropped(self):
        # One row per example in the issue, plus a few more boundaries.
        cases = [
            "bat:250", "bat:-5", "bat:99999999999999999999999",
            "pitch:999", "pitch:-181", "roll:999", "roll:181",
            "yaw:361", "yaw:-181",
            "temp:-41", "temp:151", "templ:-41", "templ:151", "temph:151", "temph:905",
            "h:-1001", "h:10001",
            "tof:-1", "tof:10001",
            "vgx:1001", "vgx:-1001", "vgy:1001", "vgz:1001",
            "time:-3",
        ]
        for packet in cases:
            with self.subTest(packet=packet):
                self.assertEqual(self.parser.parse(packet), {})

    def test_valid_edge_values_are_kept(self):
        kept = {
            "bat:0": ("battery", 0),
            "bat:100": ("battery", 100),
            "yaw:-180": ("yaw", -180),
            "yaw:359": ("yaw", 359),
            "yaw:360": ("yaw", 360),
            "pitch:180": ("pitch", 180),
            "roll:-180": ("roll", -180),
            "h:-1000": ("altitude", -1000),
            "h:10000": ("altitude", 10000),
            "h:-5": ("altitude", -5),  # a few cm below take-off
            "tof:0": ("time_of_flight", 0),
            "tof:10000": ("time_of_flight", 10000),
            "temp:-40": ("temperature", -40),
            "temph:150": ("temperature", 150),
            "vgx:-1000": ("speed_x", -1000),
            "vgx:1000": ("speed_x", 1000),
            "time:0": ("motor_time", 0),
        }
        for packet, (key, value) in kept.items():
            with self.subTest(packet=packet):
                parsed = self.parser.parse(packet)
                self.assertEqual(parsed.get(key), value)

    def test_unparsable_values_are_dropped_but_packet_survives(self):
        parsed = self.parser.parse("bat:inf;h:nan;yaw:10")
        self.assertNotIn("battery", parsed)
        self.assertNotIn("altitude", parsed)
        self.assertEqual(parsed["yaw"], 10)

    def test_warning_is_rate_limited_per_field(self):
        logger = logging.getLogger("utils.telemetry_parser")
        with self.assertLogs(logger, level="WARNING") as captured:
            self.parser.parse("bat:250")  # warns
            self.parser.parse("bat:999")  # same field, within the interval: no new warning
            self.parser.parse("pitch:999")  # different field: warns
        bat_warnings = [m for m in captured.output if "field bat" in m]
        pitch_warnings = [m for m in captured.output if "field pitch" in m]
        self.assertEqual(len(bat_warnings), 1)
        self.assertEqual(len(pitch_warnings), 1)


class TestControllerKeepsLastGoodValue(unittest.TestCase):
    def test_out_of_range_battery_leaves_current_battery_unchanged(self):
        controller = DroneController(connection=MagicMock())
        controller.current_battery = 87

        controller.update_from_telemetry(TelemetryParser().parse("bat:250"))
        self.assertEqual(controller.current_battery, 87)

        controller.update_from_telemetry(TelemetryParser().parse("bat:55"))
        self.assertEqual(controller.current_battery, 55)


if __name__ == "__main__":
    unittest.main()
