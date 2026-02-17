import dash
from dash import dcc, html
from dash.dependencies import Input, Output
import plotly.graph_objs as go
import pandas as pd
import datetime as dt


app = dash.Dash(
    __name__,
    meta_tags=[{"name": "viewport", "content": "width=device-width, initial-scale=1"}],
)
app.title = "Dashboard energia"
server = app.server


def load_data():
    df = pd.read_csv("datos_energia.csv")
    df.columns = df.columns.str.strip().str.lower()
    df['time'] = pd.to_datetime(df['time'], errors='coerce')
    df = df.dropna(subset=['time'])
    df.set_index('time', inplace=True)
    print("Columnas cargadas:", df.columns.tolist())
    print("Rango de fechas:", df.index.min(), "a", df.index.max())
    return df


data = load_data()


def plot_series(data, initial_date, proy):
    try:
        data_plot = data.loc[initial_date:].head(proy)
    except KeyError:
        # Si la fecha exacta no existe, usar la más cercana posterior
        initial_date = data.index[data.index >= initial_date][0]
        data_plot = data.loc[initial_date:].head(proy)
    
    fig = go.Figure([
        go.Scatter(
            name='Demanda energética',
            x=data_plot.index,
            y=data_plot['at_load_actual_entsoe_transparency'],
            mode='lines',
            line=dict(color="#188463", width=2),
        ),
        go.Scatter(
            name='Proyección',
            x=data_plot.index,
            y=data_plot['forecast'],
            mode='lines',
            line=dict(color="#bbffeb", width=2),
        ),
        go.Scatter(
            name='Banda superior',
            x=data_plot.index,
            y=data_plot['upper bound'],
            mode='lines',
            line=dict(width=0),
            showlegend=False,
            hoverinfo='skip'
        ),
        go.Scatter(
            name='Banda inferior',
            x=data_plot.index,
            y=data_plot['lower bound'],
            mode='lines',
            line=dict(width=0),
            fillcolor="rgba(242, 255, 251, 0.3)",
            fill='tonexty',
            showlegend=False,
            hoverinfo='skip'
        )
    ])

    fig.update_layout(
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        yaxis_title='Demanda total [MW]',
        hovermode="x unified",
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font_color="#2cfec1",
        margin=dict(l=40, r=40, t=40, b=40)
    )
    fig.update_xaxes(showgrid=True, gridwidth=0.5, gridcolor='#444444')
    fig.update_yaxes(showgrid=True, gridwidth=0.5, gridcolor='#444444')
    return fig


def description_card():
    return html.Div(
        id="description-card",
        children=[
            html.H3("Pronóstico de demanda energética - Austria"),
            html.Div(id="intro", children="Datos horarios de demanda eléctrica de ENTSO-E. Permite visualizar hasta 120 horas de proyección.")
        ],
        style={'padding': '20px', 'backgroundColor': '#1a1a1a', 'borderRadius': '8px', 'marginBottom': '20px'}
    )


def generate_control_card():
    return html.Div(
        id="control-card",
        children=[
            html.P("Fecha y hora inicial:", style={'fontWeight': 'bold', 'marginBottom': '10px'}),
            html.Div(
                children=[
                    html.Div(
                        children=[
                            dcc.DatePickerSingle(
                                id='datepicker-inicial',
                                min_date_allowed=data.index.min().date(),
                                max_date_allowed=data.index.max().date(),
                                initial_visible_month=data.index.min().date(),
                                date=(data.index.max() - pd.Timedelta(days=7)).date(),
                                display_format='DD/MM/YYYY',
                            )
                        ],
                        style={'width': '60%'}
                    ),
                    html.Div(
                        children=[
                            dcc.Dropdown(
                                id="dropdown-hora-inicial-hora",
                                options=[{"label": f"{i:02d}:00", "value": i} for i in range(24)],
                                value=(data.index.max() - pd.Timedelta(days=7)).hour,
                                clearable=False,
                            )
                        ],
                        style={'width': '35%'}
                    ),
                ],
                style={'display': 'flex', 'gap': '10px', 'alignItems': 'center'}
            ),
            html.Br(),
            html.Div(
                children=[
                    html.P("Horas a proyectar:", style={'fontWeight': 'bold'}),
                    dcc.Slider(
                        id="slider-proyeccion",
                        min=1,
                        max=120,
                        step=1,
                        value=24,
                        marks={0: '0h', 24: '24h', 48: '48h', 72: '72h', 96: '96h', 120: '120h'},
                        tooltip={"placement": "bottom", "always_visible": True},
                    )
                ]
            )
        ],
        style={'padding': '20px', 'backgroundColor': '#1a1a1a', 'borderRadius': '8px'}
    )


app.layout = html.Div(
    children=[
        html.Div(
            className="four columns",
            children=[description_card(), generate_control_card()],
            style={'padding': '20px'}
        ),
        html.Div(
            className="eight columns",
            children=[
                html.Div(
                    children=[
                        html.B("Demanda energética total en Austria [MW]", style={'fontSize': '18px', 'color': '#2cfec1'}),
                        html.Hr(style={'backgroundColor': '#444444', 'height': '1px', 'border': 'none', 'margin': '15px 0'}),
                        dcc.Graph(id="plot_series", style={'height': '550px'})
                    ],
                    style={'padding': '20px', 'backgroundColor': '#0f0f0f', 'borderRadius': '8px'}
                ),
            ],
            style={'padding': '20px'}
        ),
    ],
    style={'display': 'flex', 'backgroundColor': '#0a0a0a', 'color': '#ffffff', 'fontFamily': 'Arial, sans-serif'}
)


@app.callback(
    Output("plot_series", "figure"),
    Input("datepicker-inicial", "date"),
    Input("dropdown-hora-inicial-hora", "value"),
    Input("slider-proyeccion", "value")
)
def update_output_div(date, hour, proy):
    if date and hour is not None and proy:
        initial_date = pd.to_datetime(f"{date} {hour:02d}:00:00")
        # Ajustar a la marca de tiempo más cercana en el índice
        if initial_date not in data.index:
            initial_date = data.index[data.index >= initial_date][0] if any(data.index >= initial_date) else data.index[-1]
        return plot_series(data, initial_date, int(proy))
    return go.Figure()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8050, debug=False)

    