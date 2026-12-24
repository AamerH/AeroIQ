import time
import boto3
import pandas as pd

REGION = "us-east-1"
DATABASE = "aeroiq"
BUCKET = "aeroiq-flight-data-aamer"
OUTPUT = f"s3://{BUCKET}/athena-results/"

session = boto3.Session(
    profile_name="aeroiq",
    region_name=REGION
)

athena = session.client("athena")


def run_cloud_query(sql):
    response = athena.start_query_execution(
        QueryString=sql,
        QueryExecutionContext={"Database": DATABASE},
        ResultConfiguration={"OutputLocation": OUTPUT},
        WorkGroup="primary"
    )

    query_id = response["QueryExecutionId"]

    deadline = time.monotonic() + 120

    while True:
        execution = athena.get_query_execution(
            QueryExecutionId=query_id
        )["QueryExecution"]

        status = execution["Status"]["State"]

        if status == "SUCCEEDED":
            break

        if status in ("FAILED", "CANCELLED"):
            raise RuntimeError(
                execution["Status"].get(
                    "StateChangeReason", status
                )
            )

        if time.monotonic() > deadline:
            athena.stop_query_execution(
                QueryExecutionId=query_id
            )
            raise TimeoutError("Athena query timed out")

        time.sleep(1)

    paginator = athena.get_paginator("get_query_results")

    rows = []
    columns = None

    for page in paginator.paginate(
        QueryExecutionId=query_id
    ):
        if columns is None:
            columns = [
                col["Name"]
                for col in page["ResultSet"]
                ["ResultSetMetadata"]["ColumnInfo"]
            ]

            records = page["ResultSet"]["Rows"][1:]
        else:
            records = page["ResultSet"]["Rows"]

        for row in records:
            rows.append([
                cell.get("VarCharValue")
                for cell in row["Data"]
            ])

    stats = execution["Statistics"]

    print("\nAWS Athena Query Successful")
    print(f"Query ID: {query_id}")
    print(
        f"Data scanned: "
        f"{stats.get('DataScannedInBytes', 0) / 1024**2:.2f} MB"
    )
    print(
        f"Execution time: "
        f"{stats.get('EngineExecutionTimeInMillis', 0)} ms"
    )

    return pd.DataFrame(rows, columns=columns)


if __name__ == "__main__":

    sql = """
    SELECT
        year,
        month,
        COUNT(*) AS total_flights,
        ROUND(AVG(is_delayed) * 100, 2) AS delay_pct,
        ROUND(AVG(cancelled) * 100, 2) AS cancellation_pct,
        ROUND(AVG(arrdelay), 2) AS avg_arrival_delay
    FROM aeroiq.flights
    GROUP BY year, month
    ORDER BY year, month
    """

    df = run_cloud_query(sql)

    print("\nAEROIQ | AWS CLOUD ANALYTICS\n")
    print(df.to_string(index=False))