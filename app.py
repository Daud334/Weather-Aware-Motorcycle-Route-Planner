import streamlit as st
import folium
from streamlit_folium import st_folium
import engine

st.set_page_config(page_title="Motorcycle Route Planner", layout="wide")

# Sidebar Configuration
st.sidebar.title("Route Configuration")
st.sidebar.markdown("Adjust the parameters defined in spec.txt.")

granularity = st.sidebar.number_input("Granularity (km)", min_value=0.1, value=1.0, step=0.1)
rain_threshold = st.sidebar.number_input("Rain Threshold (mm)", min_value=0.0, value=0.0, step=0.5)
heat_threshold = st.sidebar.number_input("Heat Threshold (°C)", min_value=-20.0, value=35.0, step=1.0)

# Main Content
st.title("🏍️ Weather-Aware Motorcycle Route Planner")
st.markdown("Click on the map to set your **Start** and **End** points.")

# Initialize session state for start and end points
if "start_point" not in st.session_state:
    st.session_state.start_point = None
if "end_point" not in st.session_state:
    st.session_state.end_point = None

# Initialize map centered on Karawang, West Java
m = folium.Map(location=[-6.3, 107.3], zoom_start=11)

# Add markers for selected points
if st.session_state.start_point:
    folium.Marker(
        location=[st.session_state.start_point['lat'], st.session_state.start_point['lng']],
        popup="Start Point",
        icon=folium.Icon(color="green", icon="play")
    ).add_to(m)

if st.session_state.end_point:
    folium.Marker(
        location=[st.session_state.end_point['lat'], st.session_state.end_point['lng']],
        popup="End Point",
        icon=folium.Icon(color="red", icon="stop")
    ).add_to(m)

# Process routing and weather if both points are selected
if st.session_state.start_point and st.session_state.end_point:
    with st.spinner("Calculating route and fetching weather..."):
        try:
            waypoints, coordinates = engine.get_motorcycle_route_waypoints(
                st.session_state.start_point, 
                st.session_state.end_point, 
                granularity
            )
            if waypoints:
                route = engine.evaluate_route_weather(waypoints)
                
                # Evaluate against thresholds from sidebar
                has_rain = any(wp.precipitation > rain_threshold for wp in route.waypoints)
                has_heat = any(wp.temperature > heat_threshold for wp in route.waypoints)
                is_clear = not (has_rain or has_heat)
                
                if is_clear:
                    st.success("✅ The route is clear based on your weather thresholds!")
                elif has_rain and has_heat:
                    st.error("🚨 WARNING: The route exceeds both rain and heat thresholds!")
                elif has_rain:
                    st.error("🌧️ WARNING: Rain detected on the route!")
                elif has_heat:
                    st.error("🔥 WARNING: Extreme heat detected on the route!")
                    
                # Display Route Statistics
                st.subheader("Route Statistics")
                col1, col2, col3, col4 = st.columns(4)
                max_temp = max(wp.temperature for wp in route.waypoints)
                min_temp = min(wp.temperature for wp in route.waypoints)
                max_precip = max(wp.precipitation for wp in route.waypoints)
                
                col1.metric("Waypoints", len(route.waypoints))
                col2.metric("Max Temp", f"{max_temp:.1f} °C")
                col3.metric("Min Temp", f"{min_temp:.1f} °C")
                col4.metric("Max Rain", f"{max_precip:.1f} mm")
                
                st.markdown("---")
                
                # Plot the route polyline (swap from [Lon, Lat] to [Lat, Lon])
                folium_coords = [[lat, lon] for lon, lat in coordinates]
                folium.PolyLine(
                    folium_coords,
                    weight=5,
                    color="blue",
                    opacity=0.8
                ).add_to(m)
                
                # Fit map bounds to the route
                m.fit_bounds(m.get_bounds())
        except Exception as e:
            st.error(f"❌ Route Calculation Error: {str(e)}")

# Render map and get click data
map_data = st_folium(m, height=500, width=800)

# Handle clicks
if map_data and map_data.get("last_clicked"):
    clicked_lat = map_data["last_clicked"]["lat"]
    clicked_lng = map_data["last_clicked"]["lng"]
    
    # Avoid infinite loop by only updating if the last clicked point changed
    last_clicked = {"lat": clicked_lat, "lng": clicked_lng}
    
    if st.session_state.start_point is None:
        st.session_state.start_point = last_clicked
        st.rerun()
    elif st.session_state.end_point is None and last_clicked != st.session_state.start_point:
        st.session_state.end_point = last_clicked
        st.rerun()
    elif last_clicked != st.session_state.end_point and last_clicked != st.session_state.start_point:
        # Reset if both are already set and user clicks a new point
        st.session_state.start_point = last_clicked
        st.session_state.end_point = None
        st.rerun()

# Display selected coordinates
col1, col2 = st.columns(2)
with col1:
    st.subheader("Start Point")
    if st.session_state.start_point:
        st.write(f"Latitude: {st.session_state.start_point['lat']:.5f}")
        st.write(f"Longitude: {st.session_state.start_point['lng']:.5f}")
    else:
        st.info("Click on the map to set the start point.")

with col2:
    st.subheader("End Point")
    if st.session_state.end_point:
        st.write(f"Latitude: {st.session_state.end_point['lat']:.5f}")
        st.write(f"Longitude: {st.session_state.end_point['lng']:.5f}")
    else:
        st.info("Click on the map after setting start point to set the end point.")

# Clear button
if st.button("Clear Points"):
    st.session_state.start_point = None
    st.session_state.end_point = None
    st.rerun()
