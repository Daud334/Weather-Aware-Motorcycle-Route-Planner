import math
import requests
from typing import List, Dict
from models import Waypoint, Route

def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculates the great-circle distance between two points on the Earth surface."""
    R = 6371.0  # Earth radius in kilometers
    dLat = math.radians(lat2 - lat1)
    dLon = math.radians(lon2 - lon1)
    a = math.sin(dLat / 2)**2 + math.cos(math.radians(lat1)) * \
        math.cos(math.radians(lat2)) * math.sin(dLon / 2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

from typing import List, Dict, Tuple

def get_motorcycle_route_waypoints(origin: Dict[str, float], destination: Dict[str, float], granularity_km: float = 1.0) -> Tuple[List[Waypoint], List[List[float]]]:
    """
    Calls OSRM API for a motorcycle route and extracts waypoints at the given granularity.
    Returns a tuple of (waypoints, full_geometry_coordinates).
    """
    lat1, lon1 = origin["lat"], origin["lng"]
    lat2, lon2 = destination["lat"], destination["lng"]
    
    url = f"http://router.project-osrm.org/route/v1/motorcycle/{lon1},{lat1};{lon2},{lat2}?geometries=geojson"
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        data = response.json()
    except requests.RequestException as e:
        raise ConnectionError(f"Failed to connect to OSRM routing API: {e}")
    
    if data.get("code") != "Ok" or "routes" not in data or not data["routes"]:
        raise ValueError("No route found between the selected points.")
        
    coordinates = data["routes"][0]["geometry"]["coordinates"]
    
    if not coordinates:
        raise ValueError("OSRM returned an empty route.")
        
    waypoints = []
    # Always include the start point (Note: geojson returns [lon, lat])
    waypoints.append(Waypoint(latitude=coordinates[0][1], longitude=coordinates[0][0]))
    
    dist_accum = 0.0
    for i in range(1, len(coordinates)):
        prev_lon, prev_lat = coordinates[i-1]
        curr_lon, curr_lat = coordinates[i]
        
        dist = haversine(prev_lat, prev_lon, curr_lat, curr_lon)
        dist_accum += dist
        
        if dist_accum >= granularity_km:
            waypoints.append(Waypoint(latitude=curr_lat, longitude=curr_lon))
            dist_accum = 0.0
            
    # Always include destination if it's not the last waypoint already
    last_lon, last_lat = coordinates[-1]
    if len(waypoints) > 0:
        dist_to_last = haversine(waypoints[-1].latitude, waypoints[-1].longitude, last_lat, last_lon)
        if dist_to_last > 0.01:  # Add if > 10 meters away
            waypoints.append(Waypoint(latitude=last_lat, longitude=last_lon))
            
    return waypoints, coordinates

def evaluate_route_weather(waypoints: List[Waypoint]) -> Route:
    """
    Batches waypoints and calls Open-Meteo API for current weather in a single request,
    then returns a populated Route dataclass.
    """
    if not waypoints:
        return Route(waypoints=[])
        
    lats = ",".join(str(wp.latitude) for wp in waypoints)
    lons = ",".join(str(wp.longitude) for wp in waypoints)
    
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lats}&longitude={lons}&current=temperature_2m,precipitation"
    try:
        response = requests.get(url, timeout=10)
        data = response.json()
        
        # Handle API errors (e.g., rate limit exceeded)
        if isinstance(data, dict) and data.get("error"):
            print(f"Open-Meteo API error: {data.get('reason')}")
            return Route(waypoints=waypoints)
            
        response.raise_for_status()
        
        # Open-Meteo returns a list of responses if multiple coordinates are requested,
        # but a single dictionary if only one coordinate is requested.
        if isinstance(data, list):
            for wp, wp_data in zip(waypoints, data):
                current_data = wp_data.get("current") if isinstance(wp_data, dict) else None
                if current_data:
                    temp = current_data.get("temperature_2m")
                    precip = current_data.get("precipitation")
                    wp.temperature = float(temp) if temp is not None else 0.0
                    wp.precipitation = float(precip) if precip is not None else 0.0
        elif isinstance(data, dict):
            current_data = data.get("current")
            if current_data:
                temp = current_data.get("temperature_2m")
                precip = current_data.get("precipitation")
                waypoints[0].temperature = float(temp) if temp is not None else 0.0
                waypoints[0].precipitation = float(precip) if precip is not None else 0.0
                
    except requests.RequestException as e:
        print(f"Failed to fetch batch weather: {e}")
        # Proceed with default waypoint weather values
    except Exception as e:
        print(f"Unexpected error when processing weather data: {e}")
        
    return Route(waypoints=waypoints)
