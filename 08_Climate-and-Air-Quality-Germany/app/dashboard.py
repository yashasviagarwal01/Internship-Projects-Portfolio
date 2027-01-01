
import streamlit as st
import pandas as pd
from pathlib import Path

import plotly.express as px
import plotly.graph_objects as go

# =========================================================
# CLIMATRIC | THE LIVING CLIMATE REPORT
# =========================================================

st.set_page_config(
    page_title="CLIMATRIC | Germany Climate Report",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# -------------------- COLOUR PALETTE ----------------------

BG = "#F1EBDD"
DARK = "#142B22"
GREEN = "#315B42"
LIME = "#B7D66B"
TERRA = "#E58A52"
MUTED = "#77796F"
WHITE = "#FFFFFF"
BORDER = "#DEDACD"

# =========================================================
# CUSTOM CSS
# =========================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background: #F1EBDD;
    color: #142B22;
}

.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1500px;
}

/* SIDEBAR */

section[data-testid="stSidebar"] {
    background: #142B22;
    min-width: 275px !important;
    max-width: 275px !important;
}

section[data-testid="stSidebar"] > div {
    background: #142B22;
}

section[data-testid="stSidebar"] * {
    color: #F1EBDD;
}

.sidebar-brand {
    font-family: 'Playfair Display', serif;
    color: #B7D66B;
    font-size: 31px;
    font-weight: 700;
    letter-spacing: 1px;
    margin-bottom: 0;
}

.sidebar-subtitle {
    color: #A9B8A8;
    font-size: 10px;
    letter-spacing: 2px;
    margin-top: 3px;
    margin-bottom: 28px;
}

.sidebar-label {
    color: #B7D66B;
    font-size: 10px;
    letter-spacing: 2px;
    font-weight: 700;
    margin-top: 25px;
    margin-bottom: 12px;
}

/* VERTICAL NAVIGATION */

section[data-testid="stSidebar"] div[role="radiogroup"] {
    display: flex;
    flex-direction: column;
    gap: 7px;
}

section[data-testid="stSidebar"] div[role="radiogroup"] label {
    background: transparent;
    padding: 11px 13px;
    border-radius: 9px;
    border: 1px solid transparent;
    transition: all 0.2s ease;
}

section[data-testid="stSidebar"] div[role="radiogroup"] label:hover {
    background: #254333;
    border-color: #41634C;
}

section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) {
    background: #B7D66B;
}

section[data-testid="stSidebar"] div[role="radiogroup"] label:has(input:checked) p {
    color: #142B22 !important;
    font-weight: 700;
}

section[data-testid="stSidebar"] div[role="radiogroup"] label p {
    font-size: 13px;
    font-weight: 500;
}

/* SIDEBAR FILTERS */

section[data-testid="stSidebar"] div[data-baseweb="select"] > div {
    background: #203A2C;
    border-color: #41634C;
    border-radius: 8px;
}

section[data-testid="stSidebar"] div[data-baseweb="tag"] {
    background: #B7D66B;
}

section[data-testid="stSidebar"] div[data-baseweb="tag"] span {
    color: #142B22 !important;
}

/* MAIN HEADER */

.hero-title {
    font-family: 'Playfair Display', serif;
    color: #142B22;
    font-size: clamp(42px, 5vw, 68px);
    line-height: 1.05;
    margin-top: 10px;
    margin-bottom: 12px;
}

.hero-description {
    color: #77796F;
    font-size: 15px;
    line-height: 1.8;
    max-width: 780px;
}

.eyebrow {
    font-size: 11px;
    font-weight: 700;
    color: #315B42;
    letter-spacing: 3px;
}

/* HEADINGS */

.section-heading {
    font-family: 'Playfair Display', serif;
    color: #142B22;
    font-size: 29px;
    margin-top: 22px;
    margin-bottom: 4px;
}

.section-description {
    color: #77796F;
    font-size: 13px;
    margin-bottom: 22px;
}

/* METRIC CARDS */

.metric-card {
    background: #FFFFFF;
    border: 1px solid #E6E1D5;
    border-radius: 12px;
    padding: 20px;
    min-height: 135px;
}

.metric-label {
    color: #77796F;
    font-size: 10px;
    letter-spacing: 1.5px;
    font-weight: 700;
    text-transform: uppercase;
}

.metric-value {
    color: #142B22;
    font-family: 'Playfair Display', serif;
    font-size: 32px;
    font-weight: 600;
    margin-top: 12px;
}

.metric-note {
    color: #77796F;
    font-size: 11px;
    margin-top: 5px;
}

/* FEATURE PANEL */

.feature-panel {
    background: #142B22;
    color: #F1EBDD;
    border-radius: 14px;
    padding: 25px;
}

.feature-panel h3 {
    color: #B7D66B;
    font-family: 'Playfair Display', serif;
    font-size: 24px;
}

.feature-panel p {
    color: #D7DFD5;
    line-height: 1.8;
    font-size: 13px;
}

/* FILTERS */

div[data-testid="stMultiSelect"] span[data-baseweb="tag"] {
    background: #315B42 !important;
    border-color: #315B42 !important;
    color: white !important;
}

div[data-testid="stMultiSelect"] span[data-baseweb="tag"] svg {
    fill: white !important;
}

/* BUTTONS */

.stDownloadButton button {
    background: #315B42;
    color: white;
    border: none;
    border-radius: 8px;
}

.stDownloadButton button:hover {
    background: #142B22;
    color: white;
}

/* FOOTER */

.footer {
    text-align: center;
    color: #77796F;
    font-size: 11px;
    padding: 25px 0 10px 0;
    line-height: 2;
}

hr {
    border-color: #DEDACD;
}

/* DATA TABLE */

div[data-testid="stDataFrame"] {
    border: 1px solid #DEDACD;
    border-radius: 10px;
}
</style>
""", unsafe_allow_html=True)


# =========================================================
# =========================================================
# LOAD DATA FROM CSV FILES
# =========================================================

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "processed"


@st.cache_data
def get_weather():

    file_path = DATA_DIR / "weather_daily.csv"

    df = pd.read_csv(file_path)
    df["date_key"] = pd.to_datetime(df["date_key"])

    return df


@st.cache_data
def get_air():

    file_path = DATA_DIR / "air_daily.csv"

    df = pd.read_csv(file_path)
    df["date_key"] = pd.to_datetime(df["date_key"])

    return df


# REUSABLE DESIGN FUNCTIONS
# =========================================================

def heading(title, subtitle):

    st.markdown(
        f'<div class="section-heading">{title}</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="section-description">{subtitle}</div>',
        unsafe_allow_html=True
    )


def metric(label, value, note):

    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-label">{label}</div>
        <div class="metric-value">{value}</div>
        <div class="metric-note">{note}</div>
    </div>
    """, unsafe_allow_html=True)


def chart_style(fig, height=380):

    fig.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(
            family="DM Sans",
            color=DARK,
            size=12
        ),
        margin=dict(l=15, r=15, t=35, b=15),
        legend=dict(
            orientation="h",
            y=1.08,
            x=0
        )
    )

    fig.update_xaxes(
        showgrid=False,
        linecolor=BORDER
    )

    fig.update_yaxes(
        gridcolor="#E4E0D5",
        zeroline=False
    )

    return fig


# =========================================================
# LOAD DATA
# =========================================================

try:

    weather = get_weather()
    air = get_air()

except Exception as e:

    st.error("Database connection or data loading failed.")
    st.code(str(e))
    st.stop()

if weather.empty:
    st.error("Weather data is not available.")
    st.stop()

weather["year"] = weather["date_key"].dt.year
weather["month"] = weather["date_key"].dt.month


# =========================================================
# VERTICAL SIDEBAR
# =========================================================

with st.sidebar:

    st.markdown("""
    <div class="sidebar-brand">CLIMATRIC.</div>
    <div class="sidebar-subtitle">
    THE LIVING CLIMATE REPORT
    </div>
    """, unsafe_allow_html=True)

    st.markdown(
        '<div class="sidebar-label">EXPLORE THE REPORT</div>',
        unsafe_allow_html=True
    )

    page = st.radio(
        "Navigation",
        [
            "01 The Big Picture",
            "02 Temperature Stories",
            "03 Heatwave Watch",
            "04 Air We Breathe",
            "05 City Portraits",
            "06 Raw Data Studio"
        ],
        label_visibility="collapsed"
    )

    st.markdown("---")

    st.markdown(
        '<div class="sidebar-label">REPORT FILTERS</div>',
        unsafe_allow_html=True
    )

    available_years = sorted(
        weather["year"].dropna().unique().tolist()
    )

    available_cities = sorted(
        weather["city_name"].dropna().unique().tolist()
    )

    selected_years = st.multiselect(
        "Select years",
        available_years,
        default=available_years
    )

    selected_cities = st.multiselect(
        "Select cities",
        available_cities,
        default=available_cities
    )

    st.markdown("---")

    st.markdown("""
    <div style="font-size:10px; color:#A9B8A8; line-height:1.8;">
    DATA PERIOD<br>
    <b style="color:#B7D66B;">2015 — 2025</b><br><br>
    GEOGRAPHY<br>
    <b style="color:#B7D66B;">16 German Cities</b><br><br>
    POWERED BY<br>
    <b style="color:#B7D66B;">OPEN-METEO</b>
    </div>
    """, unsafe_allow_html=True)


# =========================================================
# APPLY FILTERS
# =========================================================

if not selected_years:
    selected_years = available_years

if not selected_cities:
    selected_cities = available_cities

wf = weather[
    weather["year"].isin(selected_years)
    & weather["city_name"].isin(selected_cities)
].copy()

if not air.empty:

    air["date_key"] = pd.to_datetime(air["date_key"])
    air["year"] = air["date_key"].dt.year

    af = air[
        air["year"].isin(selected_years)
        & air["city_name"].isin(selected_cities)
    ].copy()

else:
    af = pd.DataFrame()

if wf.empty:
    st.warning("No weather data found for these filters.")
    st.stop()


# =========================================================
# MAIN HEADER
# =========================================================

st.markdown("""
<div class="eyebrow">GERMANY · ENVIRONMENTAL INTELLIGENCE</div>

<div class="hero-title">
Climate, decoded.
</div>

<div class="hero-description">
An analytical view of Germany's changing climate —
tracking temperature patterns, extreme heat events,
weather behaviour and urban air quality across 16 cities.
</div>
""", unsafe_allow_html=True)

st.markdown("---")


# =========================================================
# PAGE 1 — THE BIG PICTURE
# =========================================================

if page == "01 The Big Picture":

    heading(
        "Germany at a glance",
        "The key climate signals emerging from the selected period."
    )

    hottest = wf.loc[wf["temp_max_c"].idxmax()]

    avg_temp = wf["temp_mean_c"].mean()
    avg_rain = wf["precipitation_mm"].mean()
    avg_sun = wf["sunshine_hours"].mean()

    c1, c2, c3, c4 = st.columns(4)

    with c1:
        metric(
            "Average temperature",
            f"{avg_temp:.1f}°C",
            "Across selected daily records"
        )

    with c2:
        metric(
            "Peak temperature",
            f"{hottest['temp_max_c']:.1f}°C",
            f"{hottest['city_name']} · "
            f"{hottest['date_key'].strftime('%d %b %Y')}"
        )

    with c3:
        metric(
            "Average rainfall",
            f"{avg_rain:.1f} mm",
            "Per city per day"
        )

    with c4:
        metric(
            "Average sunshine",
            f"{avg_sun:.1f} hrs",
            "Per city per day"
        )

    st.markdown("### The temperature story")

    yearly = (
        wf.groupby("year", as_index=False)
        ["temp_mean_c"].mean()
    )

    fig = px.area(
        yearly,
        x="year",
        y="temp_mean_c",
        markers=True
    )

    fig.update_traces(
        line_color=GREEN,
        fillcolor="rgba(183,214,107,0.35)"
    )

    fig.update_layout(
        xaxis_title="Year",
        yaxis_title="Mean temperature (°C)"
    )

    st.plotly_chart(
        chart_style(fig, 400),
        use_container_width=True
    )

    left, right = st.columns([1.3, 1])

    with left:

        st.markdown("### City temperature ranking")

        city_temp = (
            wf.groupby("city_name", as_index=False)
            ["temp_mean_c"].mean()
            .sort_values("temp_mean_c")
        )

        fig = px.bar(
            city_temp,
            x="temp_mean_c",
            y="city_name",
            orientation="h",
            color="temp_mean_c",
            color_continuous_scale=[
                "#B7D66B",
                "#315B42",
                "#E58A52"
            ]
        )

        fig.update_layout(
            xaxis_title="Mean temperature (°C)",
            yaxis_title="",
            coloraxis_showscale=False
        )

        st.plotly_chart(
            chart_style(fig, 450),
            use_container_width=True
        )

    with right:

        st.markdown("### What this report explores")

        st.markdown("""
        <div class="feature-panel">
            <h3>Beyond the numbers.</h3>
            <p>
            Explore how temperatures behave across seasons,
            identify prolonged periods of extreme heat,
            compare urban pollution levels and understand
            how environmental conditions differ between cities.
            </p>
            <p>
            Built using historical observations from
            Open-Meteo for a consistent, data-driven view.
            </p>
        </div>
        """, unsafe_allow_html=True)


# =========================================================
# PAGE 2 — TEMPERATURE STORIES
# =========================================================

elif page == "02 Temperature Stories":

    heading(
        "Temperature stories",
        "Explore long-term trends, seasonal rhythms and city differences."
    )

    yearly = (
        wf.groupby(
            ["year", "city_name"],
            as_index=False
        )["temp_mean_c"].mean()
    )

    st.markdown("### Annual temperature trends")

    fig = px.line(
        yearly,
        x="year",
        y="temp_mean_c",
        color="city_name",
        markers=True,
        labels={
            "year": "Year",
            "temp_mean_c": "Mean temperature (°C)",
            "city_name": "City"
        }
    )

    st.plotly_chart(
        chart_style(fig, 450),
        use_container_width=True
    )

    st.markdown("### Seasonal rhythm")

    seasonal = wf.copy()

    seasonal["season"] = seasonal["month"].map({
        12: "Winter", 1: "Winter", 2: "Winter",
        3: "Spring", 4: "Spring", 5: "Spring",
        6: "Summer", 7: "Summer", 8: "Summer",
        9: "Autumn", 10: "Autumn", 11: "Autumn"
    })

    seasonal_order = ["Winter", "Spring", "Summer", "Autumn"]

    col1, col2 = st.columns(2)

    with col1:

        season_avg = (
            seasonal.groupby("season", as_index=False)
            ["temp_mean_c"].mean()
        )

        fig = px.bar(
            season_avg,
            x="season",
            y="temp_mean_c",
            category_orders={"season": seasonal_order},
            color="season",
            color_discrete_sequence=[
                "#A9B6C2",
                "#B7D66B",
                "#E58A52",
                "#B59A72"
            ]
        )

        fig.update_layout(
            xaxis_title="",
            yaxis_title="Mean temperature (°C)",
            showlegend=False
        )

        st.plotly_chart(
            chart_style(fig, 350),
            use_container_width=True
        )

    with col2:

        fig = px.box(
            seasonal,
            x="season",
            y="temp_mean_c",
            category_orders={"season": seasonal_order},
            color="season",
            color_discrete_sequence=[
                "#A9B6C2",
                "#B7D66B",
                "#E58A52",
                "#B59A72"
            ]
        )

        fig.update_layout(
            xaxis_title="",
            yaxis_title="Temperature (°C)",
            showlegend=False
        )

        st.plotly_chart(
            chart_style(fig, 350),
            use_container_width=True
        )

    st.markdown("### Monthly temperature heatmap")

    heatmap_data = (
        wf.groupby(["year", "month"])["temp_mean_c"]
        .mean()
        .reset_index()
        .pivot(
            index="year",
            columns="month",
            values="temp_mean_c"
        )
    )

    fig = px.imshow(
        heatmap_data,
        aspect="auto",
        color_continuous_scale=[
            "#E9E5D9",
            "#B7D66B",
            "#315B42",
            "#E58A52"
        ],
        labels={
            "x": "Month",
            "y": "Year",
            "color": "Temperature °C"
        }
    )

    st.plotly_chart(
        chart_style(fig, 400),
        use_container_width=True
    )


# =========================================================
# PAGE 3 — HEATWAVE WATCH
# =========================================================

elif page == "03 Heatwave Watch":

    heading(
        "Heatwave watch",
        "Identifying prolonged periods of unusually high temperatures."
    )

    col1, col2 = st.columns(2)

    with col1:
        threshold = st.slider(
            "Hot-day threshold (°C)",
            25, 40, 30
        )

    with col2:
        minimum_days = st.slider(
            "Minimum consecutive days",
            2, 7, 3
        )

    events = []

    for city, group in wf.groupby("city_name"):

        group = group.sort_values("date_key").copy()

        group["hot"] = group["temp_max_c"] >= threshold

        group["group_id"] = (
            group["hot"] != group["hot"].shift()
        ).cumsum()

        hot_groups = group[group["hot"]]

        for _, event in hot_groups.groupby("group_id"):

            if len(event) >= minimum_days:

                events.append({
                    "City": city,
                    "Start date": event["date_key"].min(),
                    "End date": event["date_key"].max(),
                    "Duration": len(event),
                    "Peak temperature": event["temp_max_c"].max()
                })

    events_df = pd.DataFrame(events)

    hot_days = wf[wf["temp_max_c"] >= threshold]

    a, b, c = st.columns(3)

    with a:
        metric(
            "Hot days",
            f"{len(hot_days):,}",
            f"At or above {threshold}°C"
        )

    with b:
        metric(
            "Heatwave events",
            f"{len(events_df):,}",
            "Detected consecutive periods"
        )

    with c:

        peak = (
            hot_days["temp_max_c"].max()
            if not hot_days.empty else 0
        )

        metric(
            "Peak temperature",
            f"{peak:.1f}°C",
            "Highest selected hot-day value"
        )

    st.markdown("### Heatwave event register")

    if not events_df.empty:

        events_df = events_df.sort_values(
            "Duration",
            ascending=False
        )

        st.dataframe(
            events_df,
            use_container_width=True,
            hide_index=True
        )

        st.markdown("### Heatwave duration by city")

        fig = px.bar(
            events_df,
            x="City",
            y="Duration",
            color="Peak temperature",
            color_continuous_scale=[
                "#B7D66B",
                "#E58A52"
            ]
        )

        st.plotly_chart(
            chart_style(fig, 400),
            use_container_width=True
        )

    else:

        st.info(
            "No heatwave events were detected with the current settings."
        )

    st.caption(
        "Project definition: at least three consecutive days "
        "with daily maximum temperature at or above the selected "
        "threshold. This is an analytical definition, not an official warning."
    )


# =========================================================
# PAGE 4 — AIR WE BREATHE
# =========================================================

elif page == "04 Air We Breathe":

    heading(
        "Air we breathe",
        "Understanding particulate matter and gaseous pollutants across cities."
    )

    if af.empty:
        st.warning(
            "Air quality records are not available in the selected period."
        )
        st.stop()

    a, b, c = st.columns(3)

    with a:
        metric(
            "Average PM2.5",
            f"{af['pm25_mean'].mean():.1f}",
            "µg/m³"
        )

    with b:
        metric(
            "Average PM10",
            f"{af['pm10_mean'].mean():.1f}",
            "µg/m³"
        )

    with c:
        metric(
            "Average NO₂",
            f"{af['no2_mean'].mean():.1f}",
            "µg/m³"
        )

    st.markdown("### Pollution trend")

    pollutant = st.selectbox(
        "Select pollutant",
        ["PM2.5", "PM10", "NO₂"],
        key="air_pollutant"
    )

    column_map = {
        "PM2.5": "pm25_mean",
        "PM10": "pm10_mean",
        "NO₂": "no2_mean"
    }

    selected_column = column_map[pollutant]

    trend = (
        af.groupby("date_key", as_index=False)
        [selected_column].mean()
    )

    fig = px.line(
        trend,
        x="date_key",
        y=selected_column,
        labels={
            "date_key": "Date",
            selected_column: f"{pollutant} (µg/m³)"
        }
    )

    fig.update_traces(
        line=dict(color=TERRA, width=2)
    )

    st.plotly_chart(
        chart_style(fig, 400),
        use_container_width=True
    )

    st.markdown("### City pollution comparison")

    city_air = (
        af.groupby("city_name", as_index=False)
        [["pm25_mean", "pm10_mean", "no2_mean"]]
        .mean()
    )

    fig = px.bar(
        city_air.sort_values(selected_column),
        x=selected_column,
        y="city_name",
        orientation="h",
        color=selected_column,
        color_continuous_scale=[
            "#B7D66B",
            "#315B42",
            "#E58A52"
        ]
    )

    fig.update_layout(
        xaxis_title=f"{pollutant} (µg/m³)",
        yaxis_title="",
        coloraxis_showscale=False
    )

    st.plotly_chart(
        chart_style(fig, 430),
        use_container_width=True
    )

    st.caption(
        "Concentrations are shown in µg/m³. These values are not an official AQI."
    )


# =========================================================
# PAGE 5 — CITY PORTRAITS
# =========================================================

elif page == "05 City Portraits":

    heading(
        "City portraits",
        "Explore the climate fingerprint of an individual German city."
    )

    city = st.selectbox(
        "Choose a city",
        sorted(wf["city_name"].unique())
    )

    city_data = wf[
        wf["city_name"] == city
    ].copy()

    a, b, c = st.columns(3)

    with a:
        metric(
            "Mean temperature",
            f"{city_data['temp_mean_c'].mean():.1f}°C",
            city
        )

    with b:
        metric(
            "Highest temperature",
            f"{city_data['temp_max_c'].max():.1f}°C",
            "Daily maximum"
        )

    with c:
        metric(
            "Total rainfall",
            f"{city_data['precipitation_mm'].sum():,.0f} mm",
            "Selected period"
        )

    st.markdown("### Temperature profile")

    fig = px.line(
        city_data,
        x="date_key",
        y=[
            "temp_max_c",
            "temp_mean_c",
            "temp_min_c"
        ],
        labels={
            "date_key": "Date",
            "value": "Temperature (°C)",
            "variable": "Measure"
        },
        color_discrete_sequence=[
            TERRA,
            GREEN,
            "#A9A28B"
        ]
    )

    st.plotly_chart(
        chart_style(fig, 400),
        use_container_width=True
    )

    st.markdown("### Weather behaviour")

    monthly = (
        city_data.groupby("month", as_index=False)
        .agg(
            rainfall=("precipitation_mm", "mean"),
            sunshine=("sunshine_hours", "mean"),
            wind=("wind_max_kmh", "mean")
        )
    )

    left, right = st.columns(2)

    with left:

        fig = px.bar(
            monthly,
            x="month",
            y="rainfall",
            color_discrete_sequence=[GREEN],
            labels={
                "month": "Month",
                "rainfall": "Average rainfall (mm)"
            }
        )

        st.plotly_chart(
            chart_style(fig, 350),
            use_container_width=True
        )

    with right:

        fig = px.line(
            monthly,
            x="month",
            y="sunshine",
            markers=True,
            labels={
                "month": "Month",
                "sunshine": "Average sunshine (hours)"
            }
        )

        fig.update_traces(
            line_color=TERRA,
            marker_color=TERRA
        )

        st.plotly_chart(
            chart_style(fig, 350),
            use_container_width=True
        )

    st.markdown("### City records")

    st.dataframe(
        city_data.sort_values("date_key", ascending=False),
        use_container_width=True,
        hide_index=True
    )


# =========================================================
# PAGE 6 — RAW DATA STUDIO
# =========================================================

elif page == "06 Raw Data Studio":

    heading(
        "Raw data studio",
        "Inspect, validate and export the underlying observations."
    )

    st.markdown("### Weather dataset")

    st.write(
        f"Showing {len(wf):,} records from the selected cities and years."
    )

    st.dataframe(
        wf.sort_values("date_key", ascending=False),
        use_container_width=True,
        hide_index=True
    )

    st.download_button(
        "Download weather CSV",
        data=wf.to_csv(index=False).encode("utf-8"),
        file_name="climatric_weather_data.csv",
        mime="text/csv"
    )

    st.markdown("---")

    st.markdown("### Air quality dataset")

    if not af.empty:

        st.write(
            f"Showing {len(af):,} daily air-quality records."
        )

        st.dataframe(
            af.sort_values("date_key", ascending=False),
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "Download air quality CSV",
            data=af.to_csv(index=False).encode("utf-8"),
            file_name="climatric_air_quality_data.csv",
            mime="text/csv"
        )

    else:
        st.info("No air quality data available.")


# =========================================================
# FOOTER
# =========================================================

st.markdown("---")

st.markdown("""
<div class="footer">
<b>CLIMATRIC · THE LIVING CLIMATE REPORT</b><br>
Historical weather and air-quality analytics across 16 German cities.<br>
Data source: Open-Meteo Historical Weather & Air Quality APIs<br>
Built with Python · SQL Server · Pandas · Streamlit · Plotly
</div>
""", unsafe_allow_html=True)
