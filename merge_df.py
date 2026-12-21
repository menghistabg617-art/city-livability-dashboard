from clean_csv import df_clean
import pandas as pd

walkability = pd.read_csv("walkability_data.csv")
weather = pd.read_csv("weather_data.csv")

df_walking = pd.DataFrame(walkability)
df_weather = pd.DataFrame(weather)
df_cost = df_clean

df_merged = df_walking.merge(df_weather, on="City").merge(df_cost, on="City")

#print(df_merged.isna().sum())

df_merged = df_merged.drop(columns=['Transit Score', 'Transit Description'])
df_merged = df_merged.dropna()


df_merged.to_csv("full_data.csv", index=False)



