import panel as pn
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from sklearn.preprocessing import MinMaxScaler

pn.extension("plotly")

# ── Load data ────────────────────────────────────────────────────────────────
df = pd.read_csv("full_data.csv")

# Normalise the columns we'll use so weights are comparable (0–1, higher = better)
# For cost indices: lower is better, so we invert them
scaler = MinMaxScaler()

score_cols = {
    "Walk Score":                 ("walk",   True),   # higher = better
    "Bike Score":                 ("bike",   True),
    "avg_temp_f":                 ("temp",   True),
    "avg_rain_mm":                ("rain",   False),  # lower = better
    "avg_snow_cm":                ("snow",   False),
    "Cost of Living Index":       ("col",    False),
    "Rent Index":                 ("rent",   False),
    "Groceries Index":            ("groc",   False),
    "Restaurant Price Index":     ("rest",   False),
    "Local Purchasing Power Index":("lpp",   True),
}

norm = pd.DataFrame(
    scaler.fit_transform(df[list(score_cols.keys())].fillna(0)),
    columns=list(score_cols.keys()),
    index=df.index,
)

for col, (_, higher_is_better) in score_cols.items():
    if not higher_is_better:
        norm[col] = 1.0 - norm[col].values

# ── Sliders ──────────────────────────────────────────────────────────────────
slider_cfg = [
    ("Walk Score",                 "🚶 Walkability"),
    ("Bike Score",                 "🚴 Bikeability"),
    ("avg_temp_f",                 "🌡️ Warm Climate"),
    ("avg_rain_mm",                "☔ Low Rainfall"),
    ("avg_snow_cm",                "❄️ Low Snowfall"),
    ("Cost of Living Index",       "💰 Low Cost of Living"),
    ("Rent Index",                 "🏠 Low Rent"),
    ("Groceries Index",            "🛒 Low Grocery Cost"),
    ("Restaurant Price Index",     "🍽️ Low Restaurant Prices"),
    ("Local Purchasing Power Index","💵 Purchasing Power"),
]

sliders = {
    col: pn.widgets.FloatSlider(name=label, start=0, end=1, step=0.05, value=0.5, width=280)
    for col, label in slider_cfg
}

city_select = pn.widgets.MultiSelect(
    name="Highlight Cities",
    options=sorted(df["City"].tolist()),
    size=8,
    width=280,
)

x_axis = pn.widgets.Select(
    name="X Axis",
    options=["Cost of Living Index", "Rent Index", "Groceries Index", "Restaurant Price Index"],
    value="Cost of Living Index",
    width=280,
)

y_axis = pn.widgets.Select(
    name="Y Axis",
    options=["Walk Score", "Bike Score"],
    value="Walk Score",
    width=280,
)

size_col = pn.widgets.Select(
    name="Bubble Size",
    options=["avg_temp_f", "avg_rain_mm", "avg_snow_cm", "Local Purchasing Power Index"],
    value="avg_temp_f",
    width=280,
)

# ── Theme helpers ─────────────────────────────────────────────────────────────
DARK = {
    "template":    "plotly_dark",
    "paper_bg":    "rgba(0,0,0,0)",
    "plot_bg":     "rgba(0,0,0,0)",
    "font_color":  "#c9d1d9",
    "title_color": "#e6edf3",
    "grid_color":  "#21262d",
    "label_color": "#f0f0f0",
}
LIGHT = {
    "template":    "plotly_white",
    "paper_bg":    "rgba(0,0,0,0)",
    "plot_bg":     "rgba(0,0,0,0)",
    "font_color":  "#1a1a2e",
    "title_color": "#1a1a2e",
    "grid_color":  "#e0e0e0",
    "label_color": "#333333",
}

def get_theme():
    return DARK if pn.config.theme == "dark" else LIGHT


# ── Plot builder ─────────────────────────────────────────────────────────────
def build_plot(*args):
    weights = {col: sliders[col].value for col in sliders}
    total_w = sum(weights.values()) or 1

    match_score = sum(norm[col].values * w for col, w in weights.items()) / total_w
    plot_df = df.copy()
    plot_df["Match Score"] = match_score * 2

    x = x_axis.value
    y = y_axis.value
    sz_col = size_col.value
    t = get_theme()

    # Bubble size: normalise to 8–40px range
    raw_size = plot_df[sz_col].fillna(plot_df[sz_col].median())
    size_norm = (raw_size - raw_size.min()) / (raw_size.max() - raw_size.min() + 1e-9)
    bubble_size = 8 + size_norm * 32

    highlighted = set(city_select.value or [])

    hover = (
        "<b>%{customdata[0]}</b><br>"
        f"{x}: %{{x:.1f}}<br>"
        f"{y}: %{{y:.1f}}<br>"
        f"{sz_col}: %{{customdata[1]:.1f}}<br>"
        "Match Score: %{customdata[2]:.2f}<extra></extra>"
    )

    custom = np.stack([
        plot_df["City"].values,
        plot_df[sz_col].values,
        plot_df["Match Score"].values,
    ], axis=-1)

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=plot_df[x],
        y=plot_df[y],
        mode="markers",
        marker=dict(
            size=bubble_size,
            color=plot_df["Match Score"],
            colorscale="Viridis",
            showscale=True,
            colorbar=dict(title="Match Score", thickness=14, len=0.75),
            opacity=0.75,
            line=dict(width=0.5, color="white"),
        ),
        customdata=custom,
        hovertemplate=hover,
        name="Cities",
    ))

    if highlighted:
        h = plot_df[plot_df["City"].isin(highlighted)]
        h_size = bubble_size[plot_df["City"].isin(highlighted)]
        h_custom = custom[plot_df["City"].isin(highlighted)]
        fig.add_trace(go.Scatter(
            x=h[x],
            y=h[y],
            mode="markers+text",
            text=h["City"],
            textposition="top center",
            textfont=dict(size=11, color=t["label_color"]),
            marker=dict(
                size=h_size + 6,
                color=h["Match Score"],
                colorscale="Viridis",
                cmin=plot_df["Match Score"].min(),
                cmax=plot_df["Match Score"].max(),
                opacity=1.0,
                line=dict(width=2, color="#FFD700"),
            ),
            customdata=h_custom,
            hovertemplate=hover,
            name="Highlighted",
            showlegend=False,
        ))

    fig.update_layout(
        template=t["template"],
        paper_bgcolor=t["paper_bg"],
        plot_bgcolor=t["plot_bg"],
        font=dict(color=t["font_color"]),
        title=dict(
            text="City Match — Weighted Scatter",
            font=dict(size=18, color=t["title_color"]),
            x=0.02,
        ),
        xaxis=dict(title=x, gridcolor=t["grid_color"], zeroline=False),
        yaxis=dict(title=y, gridcolor=t["grid_color"], zeroline=False),
        margin=dict(l=60, r=20, t=60, b=60),
        height=560,
        legend=dict(bgcolor="rgba(0,0,0,0)"),
    )

    return fig


# ── Reactive plot ─────────────────────────────────────────────────────────────
@pn.depends(*sliders.values(), x_axis, y_axis, size_col, city_select)
def reactive_plot(*args):
    return pn.pane.Plotly(build_plot(), sizing_mode="stretch_width")


# ── Layout ────────────────────────────────────────────────────────────────────
slider_col = pn.Column(
    pn.pane.Markdown("## ⚖️ Priority Weights"),
    *sliders.values(),
    pn.layout.Divider(),
    pn.pane.Markdown("## 🗺️ Axes & Size"),
    x_axis, y_axis, size_col,
    pn.layout.Divider(),
    pn.pane.Markdown("## 📍 Highlight Cities"),
    city_select,
    width=310,
)

app = pn.Row(
    slider_col,
    pn.Column(reactive_plot, sizing_mode="stretch_width"),
    sizing_mode="stretch_width",
)

if __name__ == "__main__":
    app.servable(title="City Recommendation — Weighted Scatter")