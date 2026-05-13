from dataclasses import dataclass, field
from typing import List

@dataclass
class Waypoint:
    latitude: float
    longitude: float
    precipitation: float = 0.0  # Expected in mm
    temperature: float = 0.0    # Expected in °C

@dataclass
class Route:
    waypoints: List[Waypoint] = field(default_factory=list)

    @property
    def rain_warning(self) -> bool:
        """Flags the route with a rain warning if precipitation > 0mm at any waypoint."""
        return any(wp.precipitation > 0.0 for wp in self.waypoints)

    @property
    def heat_warning(self) -> bool:
        """Flags the route with a heat warning if temperature > 35°C at any waypoint."""
        return any(wp.temperature > 35.0 for wp in self.waypoints)

    @property
    def is_clear(self) -> bool:
        """Returns True if neither threshold is breached at any waypoint."""
        return not (self.rain_warning or self.heat_warning)