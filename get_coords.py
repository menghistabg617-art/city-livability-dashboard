import time
import requests
import pandas as pd
from geopy.geocoders import Nominatim
from clean_csv import list_of_cities

if __name__ == "__main__":

    geolocator = Nominatim(user_agent="city_coords_app")

    city_coords = {}

    for city in list_of_cities:
        try:
            # Get location data
            location = geolocator.geocode(city)
            if location:
                city_coords[city] = (location.latitude, location.longitude)
            else:
                city_coords[city] = (None, None)

            # Respect Nominatim's usage policy (1 request/second)
            time.sleep(1)
        except Exception as e:
            print(f"Error geocoding {city}: {e}")

    print(city_coords)