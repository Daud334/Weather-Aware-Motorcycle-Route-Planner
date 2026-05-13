import pytest
from unittest.mock import patch, MagicMock
from models import Waypoint
from engine import evaluate_route_weather

@patch('engine.requests.get')
def test_evaluate_route_weather_clear(mock_get):
    """Test a waypoint with 0mm rain and normal temperature."""
    # Mock the API response
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "current": {
            "temperature_2m": 25.0,
            "precipitation": 0.0
        }
    }
    mock_get.return_value = mock_response

    waypoint = Waypoint(latitude=-6.3, longitude=107.3)
    route = evaluate_route_weather([waypoint])

    assert len(route.waypoints) == 1
    assert route.waypoints[0].precipitation == 0.0
    assert route.waypoints[0].temperature == 25.0
    
    # Check domain logic
    assert route.rain_warning is False
    assert route.heat_warning is False
    assert route.is_clear is True

@patch('engine.requests.get')
def test_evaluate_route_weather_rain(mock_get):
    """Test a waypoint with 5mm rain."""
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "current": {
            "temperature_2m": 25.0,
            "precipitation": 5.0
        }
    }
    mock_get.return_value = mock_response

    waypoint = Waypoint(latitude=-6.3, longitude=107.3)
    route = evaluate_route_weather([waypoint])

    assert len(route.waypoints) == 1
    assert route.waypoints[0].precipitation == 5.0
    assert route.waypoints[0].temperature == 25.0
    
    # Check domain logic
    assert route.rain_warning is True
    assert route.heat_warning is False
    assert route.is_clear is False

@patch('engine.requests.get')
def test_evaluate_route_weather_heat(mock_get):
    """Test a waypoint with 38C temperature."""
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "current": {
            "temperature_2m": 38.0,
            "precipitation": 0.0
        }
    }
    mock_get.return_value = mock_response

    waypoint = Waypoint(latitude=-6.3, longitude=107.3)
    route = evaluate_route_weather([waypoint])

    assert len(route.waypoints) == 1
    assert route.waypoints[0].precipitation == 0.0
    assert route.waypoints[0].temperature == 38.0
    
    # Check domain logic
    assert route.rain_warning is False
    assert route.heat_warning is True
    assert route.is_clear is False
