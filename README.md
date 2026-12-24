# AeroIQ — Airline Operations Intelligence & Cloud Analytics Platform

An end-to-end hybrid cloud analytics and machine learning platform designed to analyze U.S. airline operations, predict flight delay risk, and support operational decision-making.

AeroIQ processes over **3.44 million flight records**, combining local analytical computing, AWS serverless infrastructure, predictive modeling, and interactive business intelligence.

## Project Highlights

| Metric | Result |
|---|---:|
| Flight records processed | 3,446,676 |
| Dataset period | January–June 2025 |
| Unique routes | 6,630 |
| ML training records | 2,188,776 |
| Test ROC-AUC | 0.6942 |
| Optimized test recall | 76.54% |
| Optimized test precision | 38.19% |
| Optimized test F1-score | 0.5096 |
| Cloud dataset size | 46.9 MB |
| Sample Athena query execution | 1.037 seconds |
| Sample Athena data scanned | 5.16 MB |
| Interactive dashboard modules | 5 |

## Technology Stack

| Layer | Technologies |
|---|---|
| Programming | Python, SQL |
| Data Engineering | Pandas, Apache Parquet, PyArrow |
| Analytical Database | DuckDB |
| Machine Learning | XGBoost, Scikit-learn |
| Business Intelligence | Streamlit, Plotly |
| Cloud Storage | Amazon S3 |
| Cloud Analytics | Amazon Athena |
| Metadata Management | AWS Glue Data Catalog |
| Cloud Security | AWS IAM |
| Cloud Integration | Boto3 |
| Version Control | Git, GitHub |

## System Architecture

```mermaid
flowchart TD
    A[US DOT BTS Flight Data] --> B[Python ETL Pipeline]
    B --> C[Apache Parquet]
    C --> D[DuckDB]
    C --> E[Amazon S3]
    D --> F[SQL Analytics]
    D --> G[XGBoost ML Pipeline]
    G --> H[Threshold Optimization]
    F --> I[Streamlit Dashboard]
    H --> I
    E --> J[Amazon Athena]
    K[AWS Glue Data Catalog] --> J
    J --> L[Boto3 Cloud Analytics]
    M[AWS IAM] --> L
```

The architecture separates local analytics and machine learning from serverless cloud analytics, allowing the dashboard to operate independently of AWS connectivity.

## Dashboard Modules

### 1. Executive Overview

- Flight volume and operational KPIs
- Airline performance benchmarking
- Cancellation and delay analysis
- Delay cause distribution
- Historical performance trends

![Executive Overview](screenshots/01_executive_overview.png)

### 2. Airport Intelligence

- Airport-level performance analysis
- Traffic volume versus delay rates
- Airport reliability benchmarking

![Airport Intelligence](screenshots/02_airport_intelligence.png)

### 3. Route Intelligence

- Route-level delay analysis
- High-risk route identification
- Configurable minimum flight volume filters

![Route Intelligence](screenshots/03_route_intelligence.png)

### 4. Flight Risk Predictor

- Individual flight delay risk estimation
- Airline, airport, route and schedule-based inputs
- Configurable operational risk interpretation
- Historical route performance comparison

![Flight Risk Predictor](screenshots/04_flight_risk_predictor.png)

### 5. Operations Command Center

- Batch flight risk scoring
- Capacity-based operational prioritization
- Configurable risk thresholds
- Historical backtesting
- CSV report exports

![Operations Command Center](screenshots/05_operations_command_center.png)

## Machine Learning Methodology

The predictive engine uses an XGBoost binary classifier to estimate the likelihood of an arrival delay of at least 15 minutes for completed, non-diverted flights.

### Features

- Reporting airline
- Origin and destination airports
- Month and day of week
- Scheduled departure hour
- Flight distance
- Scheduled elapsed time

Only features available before departure are used to reduce target leakage.

### Temporal Validation

| Dataset | Period | Records |
|---|---|---:|
| Training | January–April 2025 | 2,188,776 |
| Validation | May 2025 | 597,574 |
| Testing | June 2025 | 599,472 |

### Threshold Optimization

The classification threshold was optimized on the validation dataset using F1-score and evaluated on the June test dataset.

| Metric | Default Threshold | Optimized Threshold |
|---|---:|---:|
| Classification threshold | 0.500 | 0.175 |
| Test precision | 58.79% | 38.19% |
| Test recall | 0.36% | 76.54% |
| Test F1-score | 0.0071 | 0.5096 |
| Test accuracy | 71.77% | 58.37% |

The optimized threshold prioritizes detecting potentially delayed flights at the expense of additional false positives, reflecting an operational risk-screening use case.

## AWS Cloud Integration

AeroIQ implements a serverless cloud analytics workflow using:

- Amazon S3 for private Parquet dataset storage
- Amazon Athena for SQL analytics
- AWS Glue Data Catalog for external table metadata
- AWS IAM for restricted programmatic access
- Boto3 for executing and retrieving cloud SQL queries

The cloud dataset was validated against the local DuckDB dataset, confirming matching monthly flight counts.

### Cloud Analytics Results

| Month | Total Flights | Delay Rate |
|---|---:|---:|
| January | 539,747 | 18.79% |
| February | 504,884 | 20.77% |
| March | 600,872 | 19.59% |
| April | 583,950 | 19.66% |
| May | 605,648 | 23.60% |
| June | 611,575 | 28.26% |

A sample monthly aggregation query scanned 5.16 MB of data and completed with an Athena engine execution time of 1.037 seconds.

![AWS Athena](screenshots/06_aws_athena.png)

![Boto3 Integration](screenshots/07_boto3_integration.png)

## Repository Structure

```text
AeroIQ/
├── src/
│   ├── etl.py
│   ├── analytics.py
│   ├── train_model.py
│   ├── optimize_model.py
│   └── cloud_analytics.py
├── models/
│   ├── delay_model.joblib
│   ├── metrics.json
│   └── optimized_metrics.json
├── screenshots/
├── .streamlit/
│   └── config.toml
├── app.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/AamerH/AeroIQ.git
cd AeroIQ
```

### 2. Create a virtual environment

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Download the dataset

Download the January–June 2025 Reporting Carrier On-Time Performance datasets from the U.S. Bureau of Transportation Statistics.

Extract the CSV files into `data/raw/` and name them:

```text
flights_2025_01.csv
flights_2025_02.csv
flights_2025_03.csv
flights_2025_04.csv
flights_2025_05.csv
flights_2025_06.csv
```

### 4. Build the data pipeline

```bash
python src/etl.py
python src/analytics.py
```

### 5. Train and optimize the model (optional)

A trained model is included in the repository.

```bash
python src/train_model.py
python src/optimize_model.py
```

### 6. Launch the dashboard

```bash
streamlit run app.py
```

### 7. Run AWS cloud analytics (optional)

Configure your own private S3 bucket, Athena workgroup, Glue database and external table, and restricted IAM credentials.

Update the bucket and configuration values in `src/cloud_analytics.py` to match your environment.

```bash
aws configure --profile aeroiq
python src/cloud_analytics.py
```

AWS credentials are not included in this repository. Cloud resources may incur usage charges.

## Data Source

U.S. Department of Transportation — Bureau of Transportation Statistics (BTS).

Reporting Carrier On-Time Performance Dataset.

https://www.transtats.bts.gov/

Raw datasets and generated analytical databases are excluded from version control.

## Limitations

- Uses historical flight data rather than live flight tracking.
- Predictions apply to completed, non-diverted flights.
- Does not incorporate live weather, aircraft rotations or air traffic conditions.
- Optimized recall comes with a higher false-positive rate.
- Model risk scores have not been independently calibrated.
- Cloud query execution times may vary.
- Streamlit runs locally; AWS is used for storage and serverless SQL analytics.

## Future Enhancements

- Automated incremental data ingestion
- Weather and airport congestion integration
- Probability calibration and model monitoring
- Cloud-hosted dashboard
- Cost-sensitive operational risk optimization

## Author

**Aamer Hussain**

Master of Science in Information Systems  
The University of Texas at Arlington 

https://www.linkedin.com/in/aamerh/

Developed as an independent portfolio project demonstrating data engineering, business intelligence, machine learning, and cloud computing.


<img width="1305" height="447" alt="Screenshot 2026-12-24 at 5 01 12 pm" src="https://github.com/user-attachments/assets/a8e8b41d-d078-4304-b7eb-35724b3c0c4c" />
<img width="1710" height="939" alt="Screenshot 2026-12-24 at 5 00 07 pm" src="https://github.com/user-attachments/assets/ccee9ada-6e29-4ccf-a348-9cdfe5f326f7" />
<img width="1710" height="947" alt="Screenshot 2026-12-24 at 4 59 47 pm" src="https://github.com/user-attachments/assets/13378ff5-12cc-498b-9f86-dca3c10e6226" />
<img width="1710" height="950" alt="Screenshot 2026-12-24 at 4 58 37 pm" src="https://github.com/user-attachments/assets/3ebb3748-89a8-420b-9a2e-851638d90285" />

