
from pathlib import Path

import pandas as pd
import duckdb

# Project paths
ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
DB_PATH = ROOT / "data" / "aeroiq.duckdb"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

# Select relevant columns from BTS data
COLUMNS = [
    "FlightDate",
    "Year",
    "Month",
    "DayOfWeek",
    "Reporting_Airline",
    "Flight_Number_Reporting_Airline",
    "Origin",
    "OriginCityName",
    "Dest",
    "DestCityName",
    "CRSDepTime",
    "CRSArrTime",
    "DepDelay",
    "ArrDelay",
    "ArrDel15",
    "Cancelled",
    "CancellationCode",
    "Diverted",
    "Distance",
    "CRSElapsedTime",
    "ActualElapsedTime",
    "CarrierDelay",
    "WeatherDelay",
    "NASDelay",
    "SecurityDelay",
    "LateAircraftDelay",
]


def extract():
    files = sorted(RAW_DIR.glob("flights_*.csv"))

    if not files:
        raise FileNotFoundError("No flight CSV files found.")

    frames = []

    for file in files:
        print(f"Reading: {file.name}")
        df = pd.read_csv(file, usecols=COLUMNS)
        frames.append(df)

    df = pd.concat(frames, ignore_index=True)

    print(f"Extracted {len(df):,} flight records")
    return df


def transform(df):
    # Standardize column names
    df.columns = df.columns.str.lower()

    # Convert date column
    df["flightdate"] = pd.to_datetime(
        df["flightdate"], errors="coerce"
    )

    # Remove exact duplicate records
    before = len(df)
    df = df.drop_duplicates().copy()
    print(f"Duplicates removed: {before - len(df):,}")

    # Remove records missing essential fields
    df = df.dropna(
        subset=["flightdate", "origin", "dest",
                "reporting_airline"]
    ).copy()

    # Create useful analytical features
    df["route"] = df["origin"] + "-" + df["dest"]

    df["departure_hour"] = (
        df["crsdeptime"] // 100
    ) % 24

    df["is_weekend"] = (
        df["dayofweek"].isin([6, 7])
    ).astype(int)

    # Delay target: preserve unknown outcomes
    df["is_delayed"] = df["arrdel15"].astype("Int8")

    # Cancelled and diverted flights have no
    # comparable completed-flight delay outcome
    df.loc[
        (df["cancelled"] == 1) |
        (df["diverted"] == 1),
        "is_delayed"
    ] = pd.NA

    print(f"Cleaned records: {len(df):,}")
    print(f"Total columns: {len(df.columns)}")

    return df


def load(df):
    parquet_path = PROCESSED_DIR / "flights.parquet"

    df.to_parquet(parquet_path, index=False)

    print(f"Parquet saved: {parquet_path.name}")

    with duckdb.connect(str(DB_PATH)) as con:
        con.execute(
            """
            CREATE OR REPLACE TABLE flights AS
            SELECT * FROM read_parquet(?)
            """,
            [str(parquet_path)]
        )

        count = con.execute(
            "SELECT COUNT(*) FROM flights"
        ).fetchone()[0]

    print(f"DuckDB loaded: {count:,} records")


if __name__ == "__main__":
    print("=" * 50)
    print("AEROIQ - FLIGHT DATA PIPELINE")
    print("=" * 50)

    raw_data = extract()
    clean_data = transform(raw_data)
    load(clean_data)

    print("=" * 50)
    print("ETL PIPELINE COMPLETED SUCCESSFULLY")
    print("=" * 50)
