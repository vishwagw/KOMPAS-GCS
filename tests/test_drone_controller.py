"""DroneController safety and error-path tests.

Each test drives one branch from the coverage gap in #47 with a mocked
connection: send_command returns "ok", "error", None (timeout) or raises.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from control.drone_controller import DroneController  # noqa: E402


class FakeConnection:
    def __init__(self, response="ok", error=None):
        self.response = response
        self.error = error
        self.is_connected = True
        self.commands = []

    def send_command(self, command, timeout=None):
        self.commands.append((command, timeout))
        if self.error is not None:
            raise self.error
        return self.response


def make_flying(connection=None, altitude=0):
    controller = DroneController(connection or FakeConnection())
    controller.is_flying = True
    controller.current_altitude = altitude
    return controller


class MovementTests(unittest.TestCase):
    def test_move_up_refuses_to_exceed_max_altitude(self):
        connection = FakeConnection()
        controller = make_flying(connection, altitude=400)

        self.assertFalse(controller.move_up(200))
        self.assertEqual(connection.commands, [])

    def test_move_up_allows_exactly_max_altitude(self):
        connection = FakeConnection()
        controller = make_flying(connection, altitude=300)

        self.assertTrue(controller.move_up(200))
        self.assertEqual(connection.commands, [("up 200", 8.0)])
        self.assertEqual(controller.current_altitude, 500)

    def test_move_and_rotate_are_refused_when_not_flying(self):
        connection = FakeConnection()
        controller = DroneController(connection)

        self.assertFalse(controller.move_forward(100))
        self.assertFalse(controller.rotate_clockwise(90))
        self.assertEqual(connection.commands, [])

    def test_invalid_distance_and_rotation_are_refused(self):
        connection = FakeConnection()
        controller = make_flying(connection)

        for distance in (19, 0, 501, -5):
            self.assertFalse(controller.move_forward(distance))
        for degrees in (0, 361, -1):
            self.assertFalse(controller.rotate_clockwise(degrees))
        self.assertEqual(connection.commands, [])

    def test_rejected_or_timed_out_move_returns_false(self):
        for response in ("error", None, ""):
            with self.subTest(response=response):
                connection = FakeConnection(response=response)
                controller = make_flying(connection)

                self.assertFalse(controller.move_forward(100))
                self.assertEqual(len(connection.commands), 1)

    def test_move_that_raises_returns_false(self):
        connection = FakeConnection(error=RuntimeError("link lost"))
        controller = make_flying(connection)

        self.assertFalse(controller.move_forward(100))


class LandingTests(unittest.TestCase):
    def test_land_refuses_when_not_flying(self):
        connection = FakeConnection()
        controller = DroneController(connection)

        self.assertFalse(controller.land())
        self.assertEqual(connection.commands, [])

    def test_land_with_rejected_response_returns_false_and_stays_flying(self):
        connection = FakeConnection(response="error")
        controller = make_flying(connection)

        self.assertFalse(controller.land())
        self.assertTrue(controller.is_flying)

    def test_land_that_raises_returns_false(self):
        connection = FakeConnection(error=RuntimeError("link lost"))
        controller = make_flying(connection)

        self.assertFalse(controller.land())

    def test_emergency_stop_returns_false_when_command_raises(self):
        connection = FakeConnection(error=RuntimeError("link lost"))
        controller = make_flying(connection)

        self.assertFalse(controller.emergency_stop())
        self.assertEqual(connection.commands, [("emergency", 2.0)])


class SpeedTests(unittest.TestCase):
    def test_set_speed_rejects_out_of_range_values(self):
        connection = FakeConnection()
        controller = DroneController(connection)

        for speed in (9, 0, 101):
            self.assertFalse(controller.set_speed(speed))
        self.assertEqual(connection.commands, [])

    def test_set_speed_updates_state_on_ok(self):
        connection = FakeConnection(response="ok")
        controller = DroneController(connection)

        self.assertTrue(controller.set_speed(60))
        self.assertEqual(controller.current_speed, 60)
        self.assertEqual(connection.commands, [("speed 60", None)])


class BatteryTests(unittest.TestCase):
    def test_get_battery_level_parses_numeric_response(self):
        connection = FakeConnection(response="85")
        controller = DroneController(connection)

        self.assertEqual(controller.get_battery_level(), 85)
        self.assertEqual(controller.current_battery, 85)

    def test_get_battery_level_returns_none_for_non_numeric_response(self):
        for response in ("n/a", "", None):
            with self.subTest(response=response):
                controller = DroneController(FakeConnection(response=response))
                self.assertIsNone(controller.get_battery_level())

    def test_get_battery_level_returns_none_when_command_raises(self):
        controller = DroneController(FakeConnection(error=RuntimeError("link lost")))

        self.assertIsNone(controller.get_battery_level())
