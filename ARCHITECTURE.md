# Architecture Overview: Weather-Aware Motorcycle Route Planner

This document outlines the high-level architecture, technology stack, and key architectural decisions behind the Motorcycle Route Planner application.

## Core Stack

Our application is built on a lightweight, API-driven stack designed for rapid prototyping and real-time data processing:

- **Frontend & UI (Streamlit & Folium)**
  We use [Streamlit](https://streamlit.io/) as our core web framework. It allows us to rapidly build out interactive widgets (like threshold sliders) and state management in pure Python. The map interface is powered by `folium` and integrated via `streamlit-folium`, enabling users to visually drop start and end pins and view high-resolution route polylines.
  
- **Routing Engine (OSRM)**
  We leverage the public API of the [Open Source Routing Machine (OSRM)](http://project-osrm.org/). Specifically, we use OSRM's `motorcycle` routing profile to ensure the paths generated are optimal for two-wheeled vehicles. It returns full high-resolution geojson polylines, from which we extract our evaluation waypoints.

- **Weather Forecasting (Open-Meteo)**
  We use the [Open-Meteo API](https://open-meteo.com/) to fetch current weather conditions. Because it doesn't require API keys and returns highly accurate local forecasts (specifically `temperature_2m` and `precipitation`), it is perfect for evaluating the conditions along our generated route.

## Architectural Decisions

### 1. Batching API Calls vs. Looping
**Decision:** We extract geographic waypoints along the route at a user-configurable granularity (defaulting to 1km). Initially, we might have looped through these waypoints and called the Open-Meteo API individually. We refactored this to use Open-Meteo's batching feature—sending all waypoint coordinates in a single comma-separated URL request.

**Rationale:** 
Calling the API in a loop for dozens or hundreds of waypoints is exceptionally slow due to network latency overhead and quickly exhausts public API hourly rate limits. By batching the request, we reduce the network bottleneck to a single HTTP round trip, significantly improving the application's responsiveness and making our integration far more robust and scalable.

### 2. Strict > 0mm Rain Threshold
**Decision:** Our domain logic explicitly flags the entire route with a rain warning if precipitation at *any* waypoint is strictly greater than `0.0mm`.

**Business Reason:** 
Unlike traveling in a car where minor drizzle is negligible, our target audience consists of motorcycle commuters. For a motorcyclist, *any* amount of rain presents an immediate impact on the commute:
- **Safety:** Even light rain drastically reduces tire traction (especially when mixing with oil on the road) and impacts helmet visor visibility.
- **Comfort & Preparation:** A rider needs to know whether to put on rain gear or delay the trip. For a motorcycle commuter, the weather state is effectively binary: it is either completely dry, or it requires rain preparation. A strict `>0mm` threshold guarantees we err on the side of rider safety and predictability.
