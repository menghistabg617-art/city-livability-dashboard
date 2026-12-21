import plotly.graph_objects as go
import pandas as pd

df = pd.read_csv("full_data.csv")

categories = ["Walk Score", "Bike Score", "avg_temp_f", "avg_rain_mm", "avg_snow_cm", "Local Purchasing Power Index"]

df_pct = df.copy()
for col in categories:
    df_pct[col] = df[col].rank(pct=True, method="average") * 100

traces = []
for i, row in df_pct.iterrows():
    values = [row[c] for c in categories] + [row[categories[0]]]
    traces.append(go.Scatterpolar(
        r=values,
        theta=categories + [categories[0]],
        fill="toself",
        name=row["City"],
        visible=(i == 0),
    ))

buttons = []
for i, row in df_pct.iterrows():
    visibility = [j == i for j in range(len(df_pct))]
    buttons.append(dict(
        label=row["City"],
        method="update",
        args=[{"visible": visibility}],
    ))

fig = go.Figure(traces)
fig.update_layout(
    polar=dict(radialaxis=dict(visible=True, range=[0, 100])),
    updatemenus=[dict(
        buttons=buttons,
        direction="down",
        x=1.0,
        y=1.15,
        showactive=True,
    )],
    showlegend=False,
    title="City Livability by Percentile",
)
