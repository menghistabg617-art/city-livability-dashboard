import panel as pn
import pandas as pd
import plotly.express as px
import scatter_plot as sp
from spider_chart import fig as spider_fig
import animated_graph as ac

pn.extension('plotly')

# ── load data ──────────────────────────────────────────────
df = pd.read_csv('full_data.csv')

# ── widgets ────────────────────────────────────────────────
city_selector = pn.widgets.Select(
    name='Select City',
    options=sorted(df['City'].tolist())
)

metric_selector = pn.widgets.Select(
    name='Select Metric',
    options=['Walk Score', 'Bike Score', 'avg_temp_f', 'avg_rain_mm', 'avg_snow_cm', 'Cost of Living Index']
)

top_n_slider = pn.widgets.IntSlider(
    name='Top N Cities',
    start=5, end=50, step=5, value=10
)

# ── viz functions ──────────────────────────────────────────
def drilldown_chart(city):
    row = df[df['City'] == city].iloc[0]
    metrics = ['Walk Score', 'Bike Score', 'avg_temp_f', 'Cost of Living Index']
    fig = px.bar(x=metrics, y=[row[m] for m in metrics], title=f'{city} — All Metrics')
    return pn.pane.Plotly(fig)

def metric_cards(city):
    row = df[df['City'] == city].iloc[0]
    return pn.Row(
        pn.indicators.Number(name='Walk Score',     value=round(row['Walk Score'], 1)),
        pn.indicators.Number(name='Bike Score',     value=round(row['Bike Score'], 1)),
        pn.indicators.Number(name='Avg Temp (°F)',  value=round(row['avg_temp_f'], 1)),
        pn.indicators.Number(name='Cost of Living', value=round(row['Cost of Living Index'], 1)),
    )

# ── bind widgets to functions ──────────────────────────────
drilldown = pn.bind(drilldown_chart, city=city_selector)
cards     = pn.bind(metric_cards,    city=city_selector)

# ── tabs ───────────────────────────────────────────────────
tabs = pn.Tabs(
    ('City Detail', pn.Column(
        pn.pane.Markdown('## City Detail'),
        city_selector,
        cards,
        drilldown,
    )),
    ('Spider Chart', pn.Column(
        pn.pane.Markdown('## City Livability by Percentile'),
        pn.pane.Plotly(spider_fig, height=600),
    )),
    ('Weighted City Match', pn.Column(
        pn.pane.Markdown('## Weighted City Match'),
        sp.app,
    )),
    ('Animated View', pn.Column(
        pn.pane.Markdown('## Walkability vs Cost of Living'),
        ac.app,
    )),
)

# ── layout ─────────────────────────────────────────────────
dashboard = pn.template.FastListTemplate(
    title='U.S. City Livability Dashboard',
    main=[tabs]
)

dashboard.servable()