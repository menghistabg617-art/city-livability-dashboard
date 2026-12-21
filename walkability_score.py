import pandas as pd
import requests
import time

from city_coordinate_mapping_api_key import api_key, city_coordinates

def get_walkability(city, lat, lon):
    url = "https://api.walkscore.com/score"
    params = {
        "lat": lat,
        "lon": lon,
        "address": city,
        "transit": 1,
        "bike": 1,
        "format": "json",
        "wsapikey": api_key,
    }

    response = requests.get(url, params=params)
    data = response.json()

    result = {
        "City": city,
        "Walk Score": data.get("walkscore"),
        "Walk Description": data.get("description"),
        "Transit Score": data.get("transit", {}).get("score"),
        "Transit Description": data.get("transit", {}).get("description"),
        "Bike Score": data.get("bike", {}).get("score"),
        "Bike Description": data.get("bike", {}).get("description"),
        "Status": data.get("status"),
    }

    return result


all_results = []
for i in city_coordinates:
    lat = city_coordinates[i][0]
    lon = city_coordinates[i][1]
    result = get_walkability(i, lat, lon)
    all_results.append(result)
    time.sleep(0.5)

df_walkability = pd.DataFrame(all_results)
df_walkability.to_csv("walkability_data.csv", index=False)

print(df_walkability)