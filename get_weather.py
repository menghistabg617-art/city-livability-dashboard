import pandas as pd
import time
import requests
from geopy.geocoders import Nominatim
from city_coordinate_mapping_api_key import city_coordinates


if __name__ == "__main__":
    def get_weather(city, lat, lon):
        url = "https://archive-api.open-meteo.com/v1/archive"
        params = {
            "latitude": lat,
            "longitude": lon,
            "start_date": "2025-01-01",
            "end_date": "2025-12-31",
            "daily": "temperature_2m_mean,rain_sum,snowfall_sum",
            "temperature_unit": "fahrenheit",
            "timezone": "auto"
        }

        response = requests.get(url, params=params)
        data = response.json()
        df = pd.DataFrame(data["daily"])
        return pd.DataFrame([{
            "City": city,
            "avg_temp_f": df["temperature_2m_mean"].mean(),
            "avg_rain_mm": df["rain_sum"].mean(),
            "avg_snow_cm": df["snowfall_sum"].mean()
        }])




    all_results = []
    for i in city_coordinates:
        city = city_coordinates[i]
        lat = city[0]
        lon = city[1]
        result = get_weather(i, lat, lon)
        all_results.append(result)
        time.sleep(0.5)

    df_weather = pd.concat(all_results, ignore_index=True)
    df_weather.to_csv("weather_data.csv", index=False)

    print(df_weather)