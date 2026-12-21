import pandas as pd
import time
import requests
from geopy.geocoders import Nominatim


file = 'Cost_of_living_index.csv'
df = pd.read_csv(file)

df_clean = df[df["City"].str.contains("United States", na=False)]
df_clean.rename(columns={"City": "City_Country"}, inplace=True)
df_clean["City"] = df_clean["City_Country"].str.split(",").str[0].str.strip()

pd.set_option("display.max_columns", None)
pd.set_option("display.max_rows", None)
pd.set_option("display.width", None)
pd.set_option("display.max_colwidth", None)

list_of_cities = []

for i, row in df_clean.iterrows():
    city = row["City"].split(",")
    list_of_cities.append(city[0].strip())


import pandas as pd
import time
import requests
from geopy.geocoders import Nominatim


file = 'Cost_of_living_index.csv'
df = pd.read_csv(file)

df_clean = df[df["City"].str.contains("United States", na=False)]
df_clean.rename(columns={"City": "City_Country"}, inplace=True)
df_clean["City"] = df_clean["City_Country"].str.split(",").str[0].str.strip()

pd.set_option("display.max_columns", None)
pd.set_option("display.max_rows", None)
pd.set_option("display.width", None)
pd.set_option("display.max_colwidth", None)

list_of_cities = []

for i, row in df_clean.iterrows():
    city = row["City"].split(",")
    list_of_cities.append(city[0].strip())












