
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "aeroiq.duckdb"

QUERIES = {

    "1. EXECUTIVE KPIs": """
        SELECT
            COUNT(*) AS total_flights,
            COUNT(DISTINCT reporting_airline) AS airlines,
            COUNT(DISTINCT origin) AS origin_airports,
            COUNT(DISTINCT route) AS routes,
            ROUND(AVG(is_delayed) * 100, 2) AS delay_pct,
            ROUND(AVG(cancelled) * 100, 2) AS cancellation_pct,
            ROUND(AVG(arrdelay), 2) AS avg_arrival_delay
        FROM flights
    """,

    "2. AIRLINE PERFORMANCE": """
        SELECT
            reporting_airline AS airline,
            COUNT(*) AS total_flights,
            ROUND(AVG(is_delayed) * 100, 2) AS delay_pct,
            ROUND(AVG(cancelled) * 100, 2) AS cancellation_pct,
            ROUND(AVG(arrdelay), 2) AS avg_delay
        FROM flights
        GROUP BY reporting_airline
        ORDER BY delay_pct DESC
    """,

    "3. AIRPORT PERFORMANCE": """
        SELECT
            origin AS airport,
            COUNT(*) AS total_flights,
            ROUND(AVG(is_delayed) * 100, 2) AS delay_pct,
            ROUND(AVG(arrdelay), 2) AS avg_delay
        FROM flights
        GROUP BY origin
        HAVING COUNT(*) >= 1000
        ORDER BY delay_pct DESC
        LIMIT 10
    """,

    "4. WORST PERFORMING ROUTES": """
        SELECT
            route,
            COUNT(*) AS total_flights,
            ROUND(AVG(is_delayed) * 100, 2) AS delay_pct,
            ROUND(AVG(arrdelay), 2) AS avg_delay
        FROM flights
        GROUP BY route
        HAVING COUNT(*) >= 100
        ORDER BY delay_pct DESC
        LIMIT 10
    """,

    "5. DELAY CAUSES": """
        SELECT
            SUM(carrierdelay) AS carrier_minutes,
            SUM(weatherdelay) AS weather_minutes,
            SUM(nasdelay) AS nas_minutes,
            SUM(securitydelay) AS security_minutes,
            SUM(lateaircraftdelay) AS late_aircraft_minutes
        FROM flights
    """,

    "6. DFW AIRPORT INTELLIGENCE": """
        SELECT
            dest AS destination,
            COUNT(*) AS total_flights,
            ROUND(AVG(is_delayed) * 100, 2) AS delay_pct,
            ROUND(AVG(arrdelay), 2) AS avg_delay
        FROM flights
        WHERE origin = 'DFW'
        GROUP BY dest
        HAVING COUNT(*) >= 100
        ORDER BY delay_pct DESC
        LIMIT 10
    """
}


def run_analytics():

    with duckdb.connect(str(DB_PATH), read_only=True) as con:

        for title, query in QUERIES.items():

            print("\n" + "=" * 70)
            print(title)
            print("=" * 70)

            result = con.execute(query).df()
            print(result.to_string(index=False))


if __name__ == "__main__":
    run_analytics()
