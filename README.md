
# Veltrix AI
[![Live Demo](https://img.shields.io/badge/Live%20Demo-Streamlit-brightgreen)](https://veltrix-ai-10.streamlit.app/)

## Live Application

https://veltrix-ai-10.streamlit.app/
### Retail & Operational Intelligence Platform

**Analyze. Predict. Optimize.**

![Python](https://img.shields.io/badge/Python-3.11-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-Application-red)
![Power BI](https://img.shields.io/badge/PowerBI-Dashboard-yellow)
![MySQL](https://img.shields.io/badge/MySQL-Database-blue)
![Tests](https://img.shields.io/badge/Tests-68%20Passed-brightgreen)
![Code Quality](https://img.shields.io/badge/Ruff-Passed-brightgreen)

## Project Overview

Veltrix AI is an end-to-end retail and operational
intelligence platform that transforms historical
e-commerce data into actionable business insights.

The platform integrates data engineering, SQL analytics,
business intelligence, customer segmentation, sales
forecasting and machine learning into a unified
interactive analytics application.

## Project Highlights

| Metric | Value |
|---|---:|
| Historical orders | 99,441 |
| Unique customers in business overview | 96,096 |
| Products | 32,951 |
| Sellers | 3,095 |
| Product categories | 74 |
| Order items | 112,650 |
| Merchandise value | R$13.59 Million |
| Recorded payments | R$16.01 Million |
| Streamlit application pages | 15 |
| Power BI dashboard pages | 8 |
| Automated tests passed | 68 |

## Business Objectives

- Monitor sales and operational performance.
- Identify customer retention opportunities.
- Understand product and seller performance.
- Evaluate delivery reliability.
- Analyze regional market opportunities.
- Monitor financial reconciliation.
- Forecast historical sales trends.
- Identify experimental delivery and review risks.
- Translate analytical findings into business recommendations.

## System Architecture

```mermaid
flowchart TD
    A[Historical E-commerce Dataset] --> B[Data Ingestion]
    B --> C[Cleaning and Validation]
    C --> D[MySQL Database]
    D --> E[Advanced SQL Analytics]
    E --> F[Business Intelligence Reports]
    C --> G[Machine Learning and Forecasting]
    G --> H[Trained Models and Evaluation Reports]
    F --> I[Power BI Dashboard]
    F --> J[Streamlit Application]
    H --> J
    J --> K[Business Recommendations]
```

## Streamlit Application

The platform contains 15 interactive modules:

| Module | Functionality |
|---|---|
| Executive Overview | Business KPIs and performance summary |
| Sales & Revenue | Revenue trends, growth and seasonality |
| Customer & Retention | Repeat purchases and cohort analysis |
| Customer Segmentation | RFM analysis and customer clustering |
| Product & Seller | Product categories and seller performance |
| Logistics & Delivery | Delivery reliability and delays |
| Geographic Intelligence | Regional market analysis |
| Financial Intelligence | Payments and reconciliation |
| Customer Satisfaction | Reviews and satisfaction trends |
| Sales Forecasting | Historical sales forecasting |
| AI Delivery Risk | Experimental late-delivery scoring |
| AI Review Risk | Experimental negative-review scoring |
| Business Recommendations | Evidence-based recommendations |
| Model Performance | Model evaluation and comparison |
| About Veltrix AI | Architecture and project information |

### Application Features

- Interactive business dashboards
- Reusable KPI components
- Historical date filters
- Interactive Plotly visualizations
- Geographic analysis
- CSV report downloads
- Machine learning prediction forms
- Cached report and model loading
- Modular application architecture
- Dashboard-level error handling

## Power BI Dashboard

The Power BI report contains eight dashboard pages:

1. Executive Overview
2. Sales & Revenue Analytics
3. Customer & Retention Analytics
4. Product & Seller Performance
5. Logistics & Delivery Analytics
6. Geographic Market Intelligence
7. Financial & Payment Analytics
8. Predictive Analytics

Power BI file:

`dashboards/powerbi/Veltrix_AI.pbix`

## Data Engineering

The data engineering pipeline includes:

- Multi-dataset ingestion
- Data profiling
- Missing-value analysis
- Duplicate detection
- Data type standardization
- Date and geographic data processing
- Primary-key validation
- Foreign-key validation
- Relational integrity checks
- MySQL database integration
- Analytical report generation

## Machine Learning

### Customer Segmentation

Customer behavior is analyzed using:

- Recency
- Frequency
- Monetary value
- Customer clustering
- Segment-level business recommendations

### Sales Forecasting

Historical forecasting experiments include model
comparison using chronological validation and
mean absolute error.

The forecasting results represent historical
experiments rather than current market forecasts.

### Delivery Risk Classification

Experimental classification of potential
late-delivery risk using purchase-time features.

### Negative Review Risk Classification

Experimental classification of potential
negative customer reviews.

### Model Evaluation

Classification models are evaluated using:

- Accuracy
- Precision
- Recall
- F1-score
- F2-score
- ROC-AUC
- Average precision
- Classification thresholds
- Permutation feature importance

Baseline and advanced experiments are compared
through the Model Performance dashboard.

The interactive prediction forms use the baseline
models. Advanced model results are presented
through saved evaluation reports.

## Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python |
| Data Engineering | Pandas, NumPy |
| Database | MySQL, SQLAlchemy, PyMySQL |
| Business Intelligence | Power BI, DAX, SQL |
| Machine Learning | Scikit-learn, XGBoost |
| Forecasting | Statsmodels |
| Visualization | Plotly, Matplotlib, Seaborn |
| Application | Streamlit |
| Model Serialization | Joblib |
| Testing | Pytest, Streamlit AppTest |
| Code Quality | Ruff |
| Version Control | Git, GitHub |

## Project Structure

```text
Veltrix-AI/
|
|-- .streamlit/
|   `-- config.toml
|
|-- assets/
|   `-- css/
|       `-- style.css
|
|-- dashboard/
|   |-- components/
|   |-- services/
|   |-- utils/
|   `-- views/
|
|-- dashboards/
|   `-- powerbi/
|       `-- Veltrix_AI.pbix
|
|-- models/
|   `-- predictive_analytics/
|
|-- reports/
|   |-- analytics/
|   |-- dashboard_data/
|   |-- eda_segmentation/
|   `-- predictive_analytics/
|
|-- src/
|
|-- tests/
|   |-- test_data_ingestion.py
|   |-- test_data_preprocessing.py
|   |-- test_data_validation.py
|   |-- test_streamlit_app.py
|   `-- test_prediction_engine.py
|
|-- app.py
|-- requirements.txt
|-- .gitignore
`-- README.md
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/harshithrajB20/Veltrix-AI.git
cd Veltrix-AI
```

### 2. Create a virtual environment

Python 3.11 is recommended.

```bash
python -m venv venv
```

### 3. Activate the environment

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

Linux or macOS:

```bash
source venv/bin/activate
```

### 4. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 5. Launch the application

```bash
python -m streamlit run app.py
```

Open:

http://localhost:8501

The Streamlit application uses saved analytical
reports and trained baseline model artifacts.
A running MySQL server is not required for
dashboard-only usage.

MySQL and the original datasets are required
for rebuilding the relevant data pipelines.

## Automated Testing

| Test Category | Passed |
|---|---:|
| Data ingestion | 8 |
| Data preprocessing | 12 |
| Data validation | 8 |
| Streamlit integration | 18 |
| Prediction engine | 22 |
| Total | 68 |

Run the complete test suite:

```bash
python -m pytest -v
```

Latest verified local result:

```text
68 passed in 10.88s
```

Tests cover data integrity, preprocessing,
application rendering, model artifact compatibility,
prediction output validation and form submission.

## Code Quality

```bash
python -m ruff check app.py dashboard tests
```

Latest verified result:

```text
All checks passed!
```

Check formatting:

```bash
python -m ruff format --check app.py dashboard tests
```

## Business Value

Veltrix AI demonstrates how analytical systems
can support:

- Executive decision-making
- Revenue performance monitoring
- Customer retention strategies
- Product portfolio analysis
- Logistics improvement
- Financial monitoring
- Risk-based operational review

Recommendations represent analytical opportunities,
not verified improvements in business outcomes.

## Data and Model Limitations

- Analysis uses historical Brazilian e-commerce data.
- Different reports may use different eligible populations.
- Historical associations do not establish causality.
- Forecasts are historical forecasting experiments.
- Classification models have limited precision.
- Model scores are not calibrated probabilities.
- Predictions are not intended for autonomous decisions.
- Joblib artifacts should only be loaded from trusted sources.
- Dataset redistribution must comply with original source terms.

## Deployment Status

Local application: Tested

Cloud deployment: Pending verification

## Future Enhancements

- Automated CI/CD workflows
- REST API integration
- Improved model calibration
- Advanced model inference
- Model monitoring and drift detection
- Automated report refresh
- Containerized deployment

## Author

**Buyyakar Harshith Raj**

B.Tech Computer Science and Engineering (AI & ML)

Interests: Data Analytics, Data Science,
Artificial Intelligence, Machine Learning
and Python Development.

GitHub:
https://github.com/harshithrajB20

---

Veltrix AI | Analyze. Predict. Optimize.
