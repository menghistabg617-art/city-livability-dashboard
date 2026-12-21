import panel as pn
import pandas as pd
import plotly.graph_objects as go

pn.extension('plotly')

df = pd.read_csv('full_data.csv')

color_select = pn.widgets.Select(
    name='Color By',
    options=['avg_temp_f', 'Cost of Living Index', 'Bike Score'],
    value='avg_temp_f'
)

size_select = pn.widgets.Select(
    name='Size By',
    options=['Bike Score', 'Cost of Living Index', 'avg_temp_f'],
    value='Bike Score'
)

cost_slider = pn.widgets.IntSlider(
    name='Reveal Cities Up To Cost of Living',
    start=int(df['Cost of Living Index'].min()),
    end=int(df['Cost of Living Index'].max()) + 1,
    step=1,
    value=int(df['Cost of Living Index'].min())
)

play_button = pn.widgets.Button(name='▶ Play', button_type='success')
stop_button = pn.widgets.Button(name='⏹ Stop', button_type='danger')

cb = None

def play(event):
    global cb
    cost_slider.value = cost_slider.start
    def tick():
        if cost_slider.value < cost_slider.end:
            cost_slider.value += 1
        else:
            cb.stop()
    cb = pn.state.add_periodic_callback(tick, period=150)

def stop(event):
    global cb
    if cb is not None:
        cb.stop()
    cost_slider.value = cost_slider.start

play_button.on_click(play)
stop_button.on_click(stop)

@pn.depends(color_select, size_select, cost_slider)
def interactive_chart(color, size, cost_threshold):
    revealed = df[df['Cost of Living Index'] <= cost_threshold].copy()
    hidden = df[df['Cost of Living Index'] > cost_threshold].copy()

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=hidden['Cost of Living Index'],
        y=hidden['Walk Score'],
        mode='markers',
        marker=dict(color='lightgrey', size=8, opacity=0.3),
        hoverinfo='skip',
        showlegend=False
    ))

    if len(revealed) > 0:
        revealed = revealed.copy()
        revealed['State'] = revealed['City_Country'].str.split(',').str[1].str.strip()

        fig.add_trace(go.Scatter(
            x=revealed['Cost of Living Index'],
            y=revealed['Walk Score'],
            mode='markers',
            marker=dict(
                color=revealed[color],
                colorscale='plasma',
                size=revealed[size] / revealed[size].max() * 30 + 5,
                opacity=0.8,
                colorbar=dict(title=color)
            ),
            text=revealed['City'] + ', ' + revealed['State'],
            hoverinfo='text+x+y',
            showlegend=False
        ))
    fig.add_vline(
        x=cost_threshold,
        line_dash='dash',
        line_color='red',
        annotation_text=f'Cost: {cost_threshold}',
        annotation_position='top'
    )

    fig.update_layout(
        title='Walkability vs Cost of Living',
        xaxis_title='Cost of Living',
        yaxis_title='Walkability',
        xaxis=dict(range=[55, 105]),
        yaxis=dict(range=[50, 105]),
        height=600
    )

    return pn.pane.Plotly(fig)

app = pn.Column(
    pn.Row(color_select, size_select),
    pn.Row(play_button, stop_button, cost_slider),
    interactive_chart
)