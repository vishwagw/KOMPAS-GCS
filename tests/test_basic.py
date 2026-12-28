#!/usr/bin/env python3
"""
Basic test script for KOMPAS ground control station
Tests core functionality without requiring actual drone connection
"""

import sys
import os
import unittest
from unittest.mock import Mock

# Add src directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

class TestDroneController(unittest.TestCase):
    """Test basic drone controller functionality"""
    
    def setUp(self):
        """Set up test environment"""
        from control.drone_controller import DroneController
        
        # Create mock connection
        self.mock_connection = Mock()
        self.mock_connection.is_connected = True
        self.mock_connection.send_command.return_value = "ok"
        
        # Create controller with mock
        self.controller = DroneController(self.mock_connection)
    
    def test_controller_initialization(self):
        """Test controller initialization"""
        result = self.controller.initialize()
        self.assertTrue(result)
        self.mock_connection.send_command.assert_called()
    
    def test_movement_commands(self):
        """Test movement command validation"""
        # Valid movement
        result = self.controller.move_forward(100)
        self.assertFalse(result)  # Should fail because not flying
        
        # Invalid distance
        result = self.controller.move_forward(10)  # Too small
        self.assertFalse(result)
        
        result = self.controller.move_forward(600)  # Too large
        self.assertFalse(result)
    
    def test_speed_setting(self):
        """Test speed setting validation"""
        # Valid speed
        result = self.controller.set_speed(50)
        self.assertTrue(result)
        
        # Invalid speeds
        result = self.controller.set_speed(5)  # Too low
        self.assertFalse(result)
        
        result = self.controller.set_speed(150)  # Too high
        self.assertFalse(result)

class TestTelemetryParser(unittest.TestCase):
    """Test telemetry parsing functionality"""
    
    def setUp(self):
        """Set up test environment"""
        from utils.telemetry_parser import TelemetryParser
        self.parser = TelemetryParser()
    
    def test_battery_parsing(self):
        """Test battery level parsing"""
        telemetry = "bat:85 h:120 temp:32"
        parsed = self.parser.parse(telemetry)
        
        self.assertEqual(parsed['battery'], 85)
        self.assertEqual(parsed['altitude'], 120)
        self.assertEqual(parsed['temperature'], 32)
    
    def test_critical_alerts(self):
        """Test critical condition detection"""
        # Low battery
        parsed_data = {'battery': 8}
        alerts = self.parser.get_critical_alerts(parsed_data)
        self.assertTrue(any('CRITICAL BATTERY' in alert for alert in alerts))
        
        # High temperature
        parsed_data = {'temperature': 85}
        alerts = self.parser.get_critical_alerts(parsed_data)
        self.assertTrue(any('HIGH TEMPERATURE' in alert for alert in alerts))

    def test_out_of_range_values_are_dropped_but_valid_edges_are_kept(self):
        parsed = self.parser.parse(
            "bat:250 pitch:999 roll:-181 yaw:361 temp:900 templ:-41 "
            "h:10001 tof:-1 vgx:1001 time:-1"
        )
        self.assertNotIn('battery', parsed)
        self.assertNotIn('pitch', parsed)
        self.assertNotIn('roll', parsed)
        self.assertNotIn('yaw', parsed)
        self.assertNotIn('temperature', parsed)
        self.assertNotIn('temperature_low', parsed)
        self.assertNotIn('altitude', parsed)
        self.assertNotIn('time_of_flight', parsed)
        self.assertNotIn('speed_x', parsed)
        self.assertNotIn('motor_time', parsed)

        edge_values = self.parser.parse(
            "bat:0 h:-5 pitch:-180 roll:180 yaw:359 temp:-40 temph:150 "
            "tof:10000 vgx:-1000 vgy:1000 time:0"
        )
        self.assertEqual(edge_values['battery'], 0)
        self.assertEqual(edge_values['altitude'], -5)
        self.assertEqual(edge_values['pitch'], -180)
        self.assertEqual(edge_values['roll'], 180)
        self.assertEqual(edge_values['yaw'], 359)
        self.assertEqual(edge_values['temperature'], 150)
        self.assertEqual(edge_values['time_of_flight'], 10000)
        self.assertEqual(edge_values['speed_x'], -1000)
        self.assertEqual(edge_values['speed_y'], 1000)
        self.assertEqual(edge_values['motor_time'], 0)

        upper_edges = self.parser.parse("bat:100 h:10000 tof:0")
        self.assertEqual(upper_edges['battery'], 100)
        self.assertEqual(upper_edges['altitude'], 10000)
        self.assertEqual(upper_edges['time_of_flight'], 0)

    def test_out_of_range_warnings_are_rate_limited_per_field(self):
        with self.assertLogs('utils.telemetry_parser', level='WARNING') as captured:
            self.parser.parse('bat:250')
            self.parser.parse('bat:-5')
            self.parser.parse('pitch:999')
        self.assertEqual(len(captured.records), 2)
        self.assertIn('bat', captured.records[0].getMessage())
        self.assertIn('pitch', captured.records[1].getMessage())

    def test_out_of_range_battery_does_not_replace_last_good_controller_value(self):
        from control.drone_controller import DroneController

        controller = DroneController(connection=None)
        controller.current_battery = 85
        controller.update_from_telemetry(self.parser.parse('bat:250'))
        self.assertEqual(controller.current_battery, 85)

class TestConfiguration(unittest.TestCase):
    """Test configuration management"""
    
    def setUp(self):
        """Set up test environment"""
        from config.settings import ConfigManager
        self.config = ConfigManager()
    
    def test_default_values(self):
        """Test default configuration values"""
        drone_ip = self.config.get('network.drone_ip')
        self.assertEqual(drone_ip, '192.168.1.1')
        
        max_altitude = self.config.get('flight.max_altitude')
        self.assertEqual(max_altitude, 500)
    
    def test_config_validation(self):
        """Test configuration validation"""
        errors = self.config.validate_config()
        self.assertEqual(len(errors), 0)  # Should have no errors with defaults

class TestDroneConnection(unittest.TestCase):
    """Test the connection object without touching the network"""

    def test_object_creation(self):
        """Creating a connection does not connect"""
        from communication.wifi_connection import DroneConnection
        connection = DroneConnection("127.0.0.1", 8889, 8890)
        self.assertEqual(connection.drone_ip, "127.0.0.1")
        self.assertFalse(connection.is_connected)

if __name__ == "__main__":
    unittest.main(verbosity=2)
