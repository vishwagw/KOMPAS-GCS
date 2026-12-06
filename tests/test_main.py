"""Tests for command-line configuration overrides in main."""

import copy
import io
import os
import sys
import unittest
from contextlib import redirect_stderr
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import main
from config.settings import DEFAULT_CONFIG


class DroneIpCliTests(unittest.TestCase):
    def parse_args(self, *arguments: str):
        with patch.object(sys, "argv", ["main.py", *arguments]):
            return main.parse_args()

    def test_drone_ip_overrides_loaded_config(self):
        args = self.parse_args("--drone-ip", "192.168.10.1")
        config = copy.deepcopy(DEFAULT_CONFIG)

        main.apply_drone_ip_override(config, args.drone_ip, sim_mode=False)

        self.assertEqual(args.drone_ip, "192.168.10.1")
        self.assertEqual(config["network"]["drone_ip"], "192.168.10.1")

    def test_invalid_drone_ip_is_rejected_with_clear_error(self):
        stderr = io.StringIO()
        with redirect_stderr(stderr), self.assertRaises(SystemExit) as raised:
            self.parse_args("--drone-ip", "not-an-ip")

        self.assertEqual(raised.exception.code, 2)
        self.assertIn("invalid IPv4 address", stderr.getvalue())
        self.assertIn("not-an-ip", stderr.getvalue())

    def test_drone_ip_is_ignored_in_simulator_mode(self):
        args = self.parse_args("--sim", "--drone-ip", "192.168.10.1")
        config = copy.deepcopy(DEFAULT_CONFIG)

        with self.assertLogs(level="INFO") as logs:
            main.apply_drone_ip_override(config, args.drone_ip, sim_mode=True)

        self.assertEqual(config["network"]["drone_ip"], "192.168.1.1")
        self.assertTrue(any("Ignoring --drone-ip" in line for line in logs.output))


if __name__ == "__main__":
    unittest.main()
