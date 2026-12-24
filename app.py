
from pathlib import Path

import duckdb
import streamlit as st
import plotly.express as px

# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "data" / "aeroiq.duckdb"

st.set_page_config(
    page_title="AeroIQ | Operations Intelligence",
    page_icon="✈️",
    layout="wide",
)

AIRLINES = {
    "AA": "American Airlines",
    "DL": "Delta Air Lines",
    "UA": "United Airlines",
    "WN": "Southwest Airlines",
    "AS": "Alaska Airlines",
    "B6": "JetBlue",
    "F9": "Frontier Airlines",
    "NK": "Spirit Airlines",
    "G4": "Allegiant Air",
    "HA": "Hawaiian Airlines",
    "OO": "SkyWest Airlines",
    "OH": "PSA Airlines",
    "MQ": "Envoy Air",
    "YX": "Republic Airways",
}


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

@st.cache_data
def query(sql, params=()):
    with duckdb.connect(
        str(DB_PATH), read_only=True
    ) as con:
        return con.execute(sql, params).df()


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.title("✈️ AEROIQ")
st.sidebar.caption("Operations Intelligence Platform")

st.sidebar.divider()

airlines = query("""
    SELECT DISTINCT reporting_airline
    FROM flights
    ORDER BY reporting_airline
""")["reporting_airline"].tolist()

airports = query("""
    SELECT DISTINCT origin
    FROM flights
    ORDER BY origin
""")["origin"].tolist()

selected_airline = st.sidebar.selectbox(
    "Reporting Carrier",
    ["All"] + airlines,
    format_func=lambda x: AIRLINES.get(x, x),
)

selected_airport = st.sidebar.selectbox(
    "Origin Airport",
    ["All"] + airports,
)

conditions = ["1=1"]
params = []

if selected_airline != "All":
    conditions.append("reporting_airline = ?")
    params.append(selected_airline)

if selected_airport != "All":
    conditions.append("origin = ?")
    params.append(selected_airport)

where = " AND ".join(conditions)
params = tuple(params)

st.sidebar.divider()
st.sidebar.caption("Data source: U.S. DOT / BTS")
st.sidebar.caption("Historical flight performance")


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.title("AEROIQ")
st.subheader("Airline Operations Intelligence")
st.caption(
    "Data-driven insights for airline reliability, "
    "airport performance and operational decisions."
)

st.divider()


# --------------------------------------------------
# EXECUTIVE KPIs
# --------------------------------------------------

kpi = query(f"""
    SELECT
        COUNT(*) AS total_flights,
        AVG(is_delayed) * 100 AS delay_pct,
        AVG(cancelled) * 100 AS cancellation_pct,
        AVG(arrdelay) AS avg_delay,
        COUNT(DISTINCT route) AS routes
    FROM flights
    WHERE {where}
""", params).iloc[0]


def format_metric(value, suffix=""):
    if value != value or value is None:
        return "N/A"
    return f"{value:.2f}{suffix}"


c1, c2, c3, c4, c5 = st.columns(5)

c1.metric(
    "Total Flights",
    f"{int(kpi['total_flights']):,}"
)

c2.metric(
    "Delay Rate",
    format_metric(kpi["delay_pct"], "%")
)

c3.metric(
    "Cancellation Rate",
    format_metric(kpi["cancellation_pct"], "%")
)

c4.metric(
    "Avg Arrival Delay",
    format_metric(kpi["avg_delay"], " min")
)

c5.metric(
    "Unique Routes",
    f"{int(kpi['routes']):,}"
)

st.divider()


# --------------------------------------------------
# DASHBOARD TABS
# --------------------------------------------------

overview, airport_tab, route_tab, predictor_tab, operations_tab = st.tabs([
    "Executive Overview",
    "Airport Intelligence",
    "Route Intelligence",
    "Flight Risk Predictor",
    "Operations Command Center"
])


# --------------------------------------------------
# EXECUTIVE OVERVIEW
# --------------------------------------------------

with overview:

    left, right = st.columns(2)

    with left:

        st.subheader("Airline Reliability")

        airline_df = query(f"""
            SELECT
                reporting_airline AS airline,
                COUNT(*) AS flights,
                AVG(is_delayed) * 100 AS delay_pct
            FROM flights
            WHERE {where}
            GROUP BY reporting_airline
            ORDER BY delay_pct DESC
        """, params)

        airline_df["airline"] = (
            airline_df["airline"].map(AIRLINES)
            .fillna(airline_df["airline"])
        )

        fig = px.bar(
            airline_df,
            x="delay_pct",
            y="airline",
            orientation="h",
            color="delay_pct",
            color_continuous_scale="RdYlGn_r",
            labels={
                "delay_pct": "Delay Rate (%)",
                "airline": "Airline",
            },
            hover_data=["flights"],
        )

        fig.update_layout(
            yaxis={"autorange": "reversed"},
            coloraxis_showscale=False,
            height=450,
        )

        st.plotly_chart(fig, width="stretch")

    with right:

        st.subheader("Delay Causes")

        causes = query(f"""
            SELECT
                SUM(carrierdelay) AS Carrier,
                SUM(weatherdelay) AS Weather,
                SUM(nasdelay) AS NAS,
                SUM(securitydelay) AS Security,
                SUM(lateaircraftdelay) AS Late_Aircraft
            FROM flights
            WHERE {where}
        """, params)

        causes = causes.melt(
            var_name="Cause",
            value_name="Minutes",
        )

        causes["Minutes"] = causes["Minutes"].fillna(0)

        causes["Cause"] = causes["Cause"].replace({
            "Late_Aircraft": "Late Aircraft",
            "NAS": "National Airspace System",
        })

        fig = px.pie(
            causes,
            names="Cause",
            values="Minutes",
            hole=0.55,
        )

        fig.update_layout(height=450)

        st.plotly_chart(fig, width="stretch")

    st.subheader("Daily Delay Trend")

    daily = query(f"""
        SELECT
            flightdate,
            COUNT(*) AS flights,
            AVG(is_delayed) * 100 AS delay_pct
        FROM flights
        WHERE {where}
        GROUP BY flightdate
        ORDER BY flightdate
    """, params)

    fig = px.line(
        daily,
        x="flightdate",
        y="delay_pct",
        markers=True,
        labels={
            "flightdate": "Date",
            "delay_pct": "Delay Rate (%)",
        },
        hover_data=["flights"],
    )

    fig.update_traces(line_color="#38BDF8")

    st.plotly_chart(fig, width="stretch")


# --------------------------------------------------
# AIRPORT INTELLIGENCE
# --------------------------------------------------

with airport_tab:

    st.subheader("Airport Performance")

    airport_df = query(f"""
        SELECT
            origin AS airport,
            COUNT(*) AS flights,
            ROUND(
                AVG(is_delayed) * 100, 2
            ) AS delay_pct,
            ROUND(
                AVG(cancelled) * 100, 2
            ) AS cancellation_pct,
            ROUND(
                AVG(arrdelay), 2
            ) AS avg_delay
        FROM flights
        WHERE {where}
        GROUP BY origin
        HAVING COUNT(*) >= 100
        ORDER BY flights DESC
    """, params)

    fig = px.scatter(
        airport_df,
        x="flights",
        y="delay_pct",
        size="flights",
        color="delay_pct",
        hover_name="airport",
        color_continuous_scale="RdYlGn_r",
        labels={
            "flights": "Flight Volume",
            "delay_pct": "Delay Rate (%)",
        },
    )

    st.plotly_chart(fig, width="stretch")

    st.dataframe(
        airport_df,
        width="stretch",
        hide_index=True,
    )


# --------------------------------------------------
# ROUTE INTELLIGENCE
# --------------------------------------------------

with route_tab:

    st.subheader("High-Risk Routes")

    minimum_flights = st.slider(
        "Minimum number of flights",
        min_value=10,
        max_value=500,
        value=100,
        step=10,
    )

    route_df = query(f"""
        SELECT
            route,
            COUNT(*) AS flights,
            ROUND(
                AVG(is_delayed) * 100, 2
            ) AS delay_pct,
            ROUND(
                AVG(arrdelay), 2
            ) AS avg_delay
        FROM flights
        WHERE {where}
        GROUP BY route
        HAVING COUNT(*) >= ?
            AND COUNT(is_delayed) > 0
        ORDER BY delay_pct DESC
        LIMIT 20
    """, params + (minimum_flights,))

    fig = px.bar(
        route_df,
        x="delay_pct",
        y="route",
        orientation="h",
        color="delay_pct",
        color_continuous_scale="Reds",
        hover_data=["flights", "avg_delay"],
        labels={
            "delay_pct": "Delay Rate (%)",
            "route": "Route",
        },
    )

    fig.update_layout(
        yaxis={"autorange": "reversed"},
        coloraxis_showscale=False,
        height=600,
    )

    st.plotly_chart(fig, width="stretch")

    st.dataframe(
        route_df,
        width="stretch",
        hide_index=True,
    )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "AeroIQ | MS Information Systems Portfolio Project | "
    "Python · DuckDB · Streamlit · Plotly"
)

st.caption(
    "Delay rate uses known arrival outcomes and a "
    "15-minute delay threshold. Cancelled and diverted "
    "flights are excluded from that rate."
)
import joblib
import json
import pandas as pd

# ==================================================
# FLIGHT RISK PREDICTOR
# ==================================================

@st.cache_resource
def load_prediction_model():
    return joblib.load(
        ROOT / "models" / "delay_model.joblib"
    )


@st.cache_data
def load_model_metrics():

    with open(ROOT / "models" / "metrics.json") as f:
        metrics = json.load(f)

    with open(
        ROOT / "models" / "optimized_metrics.json"
    ) as f:
        optimized = json.load(f)

    return metrics, optimized


with predictor_tab:

    st.header("Flight Risk Predictor")

    st.markdown(
        "Machine learning-powered assessment of "
        "pre-departure flight delay risk."
    )

    model = load_prediction_model()
    metrics, optimized = load_model_metrics()

    threshold = optimized["threshold"]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Model ROC-AUC",
        f"{metrics['test']['roc_auc']:.3f}"
    )

    col2.metric(
        "Delay Detection Recall",
        f"{optimized['test_recall']:.1%}"
    )

    col3.metric(
        "Training Records",
        f"{metrics['training_records']:,}"
    )

    st.divider()

    st.subheader("Configure Flight")

    left, right = st.columns(2)

    with left:

        airline = st.selectbox(
            "Airline",
            options=list(AIRLINES.keys()),
            format_func=lambda x: AIRLINES[x],
            key="predict_airline"
        )

        origins = query("""
            SELECT DISTINCT origin
            FROM flights
            ORDER BY origin
        """)["origin"].tolist()

        origin = st.selectbox(
            "Origin Airport",
            origins,
            index=origins.index("DFW")
            if "DFW" in origins else 0,
            key="predict_origin"
        )

        destinations = query("""
            SELECT DISTINCT dest
            FROM flights
            WHERE origin = ?
              AND reporting_airline = ?
            ORDER BY dest
        """, (origin, airline))["dest"].tolist()

        if not destinations:
            st.warning(
                "No historical routes found for "
                "this airline and origin."
            )

        destination = st.selectbox(
            "Destination Airport",
            destinations,
            key="predict_destination"
        )

    with right:

        month = st.selectbox(
            "Month",
            [1, 2, 3, 4, 5, 6],
            format_func=lambda x: [
                "January", "February", "March",
                "April", "May", "June"
            ][x - 1]
        )

        day = st.selectbox(
            "Day of Week",
            [1, 2, 3, 4, 5, 6, 7],
            format_func=lambda x: [
                "Monday", "Tuesday", "Wednesday",
                "Thursday", "Friday", "Saturday",
                "Sunday"
            ][x - 1]
        )

        hour = st.slider(
            "Scheduled Departure Hour",
            0, 23, 17,
            format="%d:00"
        )

    if destination:

        route_stats = query("""
            SELECT
                MEDIAN(distance) AS distance,
                MEDIAN(crselapsedtime) AS duration,
                COUNT(*) AS flights,
                AVG(is_delayed) AS delay_rate
            FROM flights
            WHERE reporting_airline = ?
              AND origin = ?
              AND dest = ?
        """, (airline, origin, destination))

        distance = float(
            route_stats.iloc[0]["distance"]
        )

        duration = float(
            route_stats.iloc[0]["duration"]
        )

        historical_rate = float(
            route_stats.iloc[0]["delay_rate"]
        )

        a, b, c = st.columns(3)

        a.metric(
            "Route Distance",
            f"{distance:,.0f} miles"
        )

        b.metric(
            "Typical Scheduled Duration",
            f"{duration:,.0f} min"
        )

        c.metric(
            "Historical Route Delay Rate",
            f"{historical_rate:.1%}"
        )

        if st.button(
            "Analyze Flight Risk",
            type="primary",
            width="stretch"
        ):

            flight = pd.DataFrame([{
                "reporting_airline": airline,
                "origin": origin,
                "dest": destination,
                "month": month,
                "dayofweek": day,
                "departure_hour": hour,
                "distance": distance,
                "crselapsedtime": duration
            }])

            probability = float(
                model.predict_proba(flight)[0, 1]
            )

            st.divider()

            st.subheader("Risk Assessment")

            result_col, gauge_col = st.columns(2)

            with result_col:

                st.metric(
                    "Estimated Delay Probability",
                    f"{probability:.1%}"
                )

                if probability >= threshold:

                    st.warning(
                        "Elevated risk: flight flagged "
                        "for operational review."
                    )

                else:

                    st.success(
                        "Below the model's operational "
                        "alert threshold."
                    )

                st.caption(
                    f"Decision threshold: {threshold:.1%}"
                )

            with gauge_col:

                import plotly.graph_objects as go

                gauge = go.Figure(go.Indicator(
                    mode="gauge+number",
                    value=probability * 100,
                    number={"suffix": "%"},
                    title={"text": "Delay Risk"},
                    gauge={
                        "axis": {"range": [0, 100]},
                        "bar": {"color": "#38BDF8"},
                        "steps": [
                            {
                                "range": [
                                    0, threshold * 100
                                ],
                                "color": "#14532D"
                            },
                            {
                                "range": [
                                    threshold * 100, 100
                                ],
                                "color": "#78350F"
                            }
                        ],
                        "threshold": {
                            "line": {
                                "color": "#FBBF24",
                                "width": 4
                            },
                            "value": threshold * 100
                        }
                    }
                ))

                gauge.update_layout(
                    height=280,
                    margin=dict(
                        l=25, r=25, t=50, b=20
                    ),
                    paper_bgcolor="rgba(0,0,0,0)"
                )

                st.plotly_chart(
                    gauge,
                    width="stretch"
                )

            st.subheader("Operational Recommendations")

            if probability >= threshold:

                st.markdown("""
                - Prioritize the flight for monitoring.
                - Review aircraft and crew readiness.
                - Check airport congestion and weather.
                - Assess potential connection disruptions.
                """)

            else:

                st.markdown("""
                - Continue standard operational monitoring.
                - Reassess if weather or conditions change.
                """)

    st.divider()

    st.caption(
        "Experimental XGBoost model trained on "
        "January-April 2025 BTS flight data. "
        "Threshold selected using May data and "
        "evaluated using June data. Predictions "
        "exclude cancellations and diversions. "
        "Historical route statistics use the full "
        "six-month dataset. No live weather or "
        "aircraft tracking data is incorporated. "
        "Probability estimates are not independently "
        "calibrated."
    )

# ==================================================
# OPERATIONS COMMAND CENTER
# ==================================================

with operations_tab:

    st.header("Operations Command Center")

    st.markdown(
        "Batch flight risk assessment, operational "
        "prioritization and historical backtesting."
    )

    st.info(
        "Historical simulation using June 2025 flight "
        "schedules. This is not a live flight tracker."
    )

    model = load_prediction_model()
    metrics, optimized = load_model_metrics()

    # --------------------------------------------------
    # CONFIGURATION
    # --------------------------------------------------

    col1, col2, col3 = st.columns(3)

    with col1:

        ops_airports = query("""
            SELECT DISTINCT origin
            FROM flights
            WHERE month = 6
            ORDER BY origin
        """)["origin"].tolist()

        ops_airport = st.selectbox(
            "Operating Airport",
            ops_airports,
            index=ops_airports.index("DFW")
            if "DFW" in ops_airports else 0,
            key="ops_airport"
        )

    with col2:

        ops_airline = st.selectbox(
            "Reporting Carrier",
            ["All"] + list(AIRLINES.keys()),
            format_func=lambda x: (
                "All Airlines" if x == "All"
                else AIRLINES[x]
            ),
            key="ops_airline"
        )

    with col3:

        from datetime import date

        ops_date = st.date_input(
            "Operating Date",
            value=date(2025, 6, 15),
            min_value=date(2025, 6, 1),
            max_value=date(2025, 6, 30),
            key="ops_date"
        )

    threshold = st.slider(
        "Operational Alert Threshold (%)",
        min_value=5.0,
        max_value=60.0,
        value=round(
            optimized["threshold"] * 100, 1
        ),
        step=0.5,
        key="ops_threshold"
    ) / 100

    review_capacity = st.slider(
        "Maximum Flights for Priority Review",
        min_value=10,
        max_value=200,
        value=25,
        step=5
    )

    # --------------------------------------------------
    # RETRIEVE HISTORICAL FLIGHT SCHEDULE
    # --------------------------------------------------

    ops_sql = """
        SELECT
            flightdate,
            reporting_airline,
            flight_number_reporting_airline,
            origin,
            dest,
            month,
            dayofweek,
            departure_hour,
            crsdeptime,
            distance,
            crselapsedtime,
            is_delayed
        FROM flights
        WHERE origin = ?
          AND CAST(flightdate AS DATE) = ?
    """

    ops_params = [ops_airport, ops_date]

    if ops_airline != "All":

        ops_sql += " AND reporting_airline = ?"
        ops_params.append(ops_airline)

    schedule = query(
        ops_sql, tuple(ops_params)
    ).copy()

    features = [
        "reporting_airline",
        "origin",
        "dest",
        "month",
        "dayofweek",
        "departure_hour",
        "distance",
        "crselapsedtime"
    ]

    schedule = schedule.dropna(
        subset=features
    ).copy()

    if schedule.empty:

        st.warning(
            "No eligible flights found for "
            "the selected configuration."
        )

    else:

        # ----------------------------------------------
        # BATCH MACHINE LEARNING INFERENCE
        # ----------------------------------------------

        schedule["risk_score"] = (
            model.predict_proba(
                schedule[features]
            )[:, 1]
        )

        schedule["flagged"] = (
            schedule["risk_score"] >= threshold
        )

        schedule = schedule.sort_values(
            "risk_score",
            ascending=False
        ).reset_index(drop=True)

        schedule["risk_rank"] = (
            schedule.index + 1
        )

        schedule["priority"] = "Standard"

        schedule.loc[
            schedule["flagged"],
            "priority"
        ] = "Elevated"

        schedule.loc[
            schedule["flagged"] &
            (
                schedule["risk_rank"]
                <= review_capacity
            ),
            "priority"
        ] = "Priority Review"

        schedule["flight"] = (
            schedule["reporting_airline"]
            + " "
            + schedule[
                "flight_number_reporting_airline"
            ].astype(str)
        )

        schedule["route"] = (
            schedule["origin"]
            + " → "
            + schedule["dest"]
        )

        schedule["risk_pct"] = (
            schedule["risk_score"] * 100
        )

        schedule["departure"] = (
            schedule["crsdeptime"]
            .astype(int)
            .apply(
                lambda x: (
                    f"{x // 100:02d}:"
                    f"{x % 100:02d}"
                )
            )
        )

        # ----------------------------------------------
        # EXECUTIVE KPIs
        # ----------------------------------------------

        st.divider()

        total = len(schedule)

        flagged = int(
            schedule["flagged"].sum()
        )

        priority_count = int(
            (
                schedule["priority"]
                == "Priority Review"
            ).sum()
        )

        k1, k2, k3, k4 = st.columns(4)

        k1.metric(
            "Scheduled Flights",
            f"{total:,}"
        )

        k2.metric(
            "Flagged Flights",
            f"{flagged:,}"
        )

        k3.metric(
            "Average Risk Score",
            f"{schedule['risk_score'].mean():.1%}"
        )

        k4.metric(
            "Priority Review Queue",
            f"{priority_count:,}"
        )

        # ----------------------------------------------
        # RISK VISUALIZATION
        # ----------------------------------------------

        chart1, chart2 = st.columns(2)

        with chart1:

            st.subheader("Risk Distribution")

            fig = px.histogram(
                schedule,
                x="risk_pct",
                nbins=25,
                labels={
                    "risk_pct": "Delay Risk (%)"
                },
                color_discrete_sequence=[
                    "#38BDF8"
                ]
            )

            fig.add_vline(
                x=threshold * 100,
                line_dash="dash",
                line_color="#FBBF24",
                annotation_text="Alert Threshold"
            )

            st.plotly_chart(
                fig,
                width="stretch"
            )

        with chart2:

            st.subheader("Risk by Departure Hour")

            hourly = schedule.groupby(
                "departure_hour",
                as_index=False
            ).agg(
                average_risk=("risk_pct", "mean"),
                flights=("flight", "count")
            )

            fig = px.bar(
                hourly,
                x="departure_hour",
                y="average_risk",
                color="average_risk",
                color_continuous_scale="RdYlGn_r",
                hover_data=["flights"],
                labels={
                    "departure_hour": "Departure Hour",
                    "average_risk": "Average Risk (%)"
                }
            )

            st.plotly_chart(
                fig,
                width="stretch"
            )

        # ----------------------------------------------
        # OPERATIONAL PRIORITY QUEUE
        # ----------------------------------------------

        st.subheader("Flight Risk Priority Queue")

        st.caption(
            "Flights ranked by model-estimated delay "
            "risk. Review capacity is configurable."
        )

        display = schedule[[
            "risk_rank",
            "flight",
            "route",
            "departure",
            "risk_pct",
            "priority"
        ]].copy()

        display.columns = [
            "Rank",
            "Flight",
            "Route",
            "Departure",
            "Risk (%)",
            "Priority"
        ]

        st.dataframe(
            display,
            hide_index=True,
            width="stretch",
            height=450,
            column_config={
                "Risk (%)": st.column_config.ProgressColumn(
                    "Delay Risk",
                    format="%.1f%%",
                    min_value=0,
                    max_value=100
                )
            }
        )

        st.download_button(
            "Download Operations Report (CSV)",
            data=display.to_csv(index=False),
            file_name=(
                f"aeroiq_{ops_airport}_{ops_date}.csv"
            ),
            mime="text/csv",
            width="stretch"
        )

        # ----------------------------------------------
        # HISTORICAL BACKTESTING
        # ----------------------------------------------

        st.divider()

        st.subheader("Historical Backtesting")

        st.caption(
            "Compare model alerts with recorded "
            "outcomes. Actual outcomes are used only "
            "for evaluation, not prediction."
        )

        known = schedule.dropna(
            subset=["is_delayed"]
        ).copy()

        if not known.empty:

            actual_delays = int(
                known["is_delayed"].sum()
            )

            detected = int(
                (
                    known["flagged"] &
                    (known["is_delayed"] == 1)
                ).sum()
            )

            false_alarms = int(
                (
                    known["flagged"] &
                    (known["is_delayed"] == 0)
                ).sum()
            )

            recall = (
                detected / actual_delays
                if actual_delays else 0
            )

            b1, b2, b3, b4 = st.columns(4)

            b1.metric(
                "Actual Delays",
                actual_delays
            )

            b2.metric(
                "Detected Delays",
                detected
            )

            b3.metric(
                "False Alarms",
                false_alarms
            )

            b4.metric(
                "Detection Recall",
                f"{recall:.1%}"
                if actual_delays else "N/A"
            )

        st.caption(
            "Experimental decision-support system. "
            "Risk estimates are conditional on completed "
            "non-diverted flights. Priority ranking uses "
            "delay risk, not financial impact or passenger "
            "connection data. No live operational data "
            "is incorporated."
        )

