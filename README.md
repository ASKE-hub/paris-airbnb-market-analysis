Paris Airbnb Market Analysis
📊 Project Overview

This project explores a snapshot of Paris Airbnb listings using Python: neighborhood pricing, accommodation capacity and descriptive groups based on host start dates. The snapshot does not establish historical market trends or effects of the 2015 regulations.

The project follows a complete data analysis workflow, from data profiling and quality assurance to data preparation, exploratory analysis, visualization, and business insights.

🎯 Project Objectives

The analysis focuses on:

Profiling and quality-checking the Airbnb listings dataset
Preparing the data for analysis and visualization
Comparing average prices across Paris neighborhoods
Analyzing prices based on the number of guests accommodated
Identifying the most expensive neighborhood in Paris
Counting snapshot listings by host-start year
Comparing snapshot prices across host-start cohorts
Discussing interpretation limits around the 2015 regulations
🛠️ Tools & Technologies
Python
Pandas
Matplotlib
Jupyter Notebook
Data Cleaning
Exploratory Data Analysis (EDA)
Data Visualization
🔍 Analysis Workflow
1. Data Profiling & Quality Assurance

The dataset was initially profiled to understand its structure and quality.

Tasks included:

Loading the Airbnb listings data
Converting date fields into datetime format
Filtering the dataset to Paris listings
Selecting relevant analytical columns
Checking for missing values
Calculating minimum, maximum, and average values for numeric fields
2. Data Preparation

Several analytical DataFrames were created to support the visualizations:

Average price by neighborhood
Average price by accommodation capacity in the most expensive neighborhood
Snapshot mean price and listing count by host-start year
3. Data Visualization

The analysis includes several visualizations:

Average Airbnb price by neighborhood
Average price by accommodation capacity
Listing counts by host-start cohort
Snapshot mean price by host-start cohort
Comparison of cohort listing counts and snapshot mean prices using a dual-axis chart

## 📊 Project Visualizations

### Average Airbnb Price by Neighborhood

![Average Price by Neighborhood](Images/average%20listing%20price%20by%20Paris%20neighborhood.png)

### Average Price by Accommodation Capacity

![Average Price by Accommodates](Images/average%20listing%20price%20by%20Accommodation%20Number.png)

### Listing Counts by Host-Start Year

![Snapshot listing counts by host-start year](Images/New%20AirBnb%20Hosts%20in%20Paris%20over%20time.png)

### Snapshot Mean Price by Host-Start Year

![Snapshot mean price by host-start year](Images/Average%20AirBnb%20Price%20in%20Paris%20over%20time.png)

### Cohort Listing Counts vs. Snapshot Mean Price

![Cohort listing counts and snapshot mean prices](Images/new_hosts_vs_average_price.png)


📈 Key Business Questions

The project explores questions such as:

Which neighborhoods in Paris have the highest average Airbnb prices?
How does accommodation capacity affect listing prices?
Which neighborhood is the most expensive?
How many snapshot listings belong to each host-start cohort?
How do snapshot mean prices differ across host-start cohorts?
What can and cannot be inferred from cohort differences around 2015?
💡 Key Insights

The notebook and figures document the original exploratory analysis of neighborhood pricing, accommodation capacity and snapshot listings grouped by host start date.

A host-start cohort counts listings present in the snapshot, not all new hosts in that year. Its mean price is a snapshot price, not the historical price in that year. These comparisons cannot establish a causal effect of regulation.

Original notebook and figure labels are preserved as historical artifacts; the captions here clarify their interpretation. Numerical outputs have not been independently reproduced: original source data and a pinned execution environment are absent.

📂 Project Structure
paris-airbnb-market-analysis/
│
├── README.md
│
└── paris_airbnb_analysis.ipynb
📌 Dataset

The analysis uses an Airbnb listings dataset containing Paris property listings.

The original dataset is not included in this repository due to its file size.

A clean notebook execution remains unverified until authorized source data and compatible, pinned dependencies are available.

🚀 Project Skills Demonstrated

This project demonstrates practical experience in:

Data Cleaning
Data Quality Assurance
Data Transformation
Exploratory Data Analysis
Statistical Analysis
Data Visualization
Descriptive Cohort Analysis
Business Insight Generation
Python-based Data Analytics
👨‍💻 Author

ASKE-hub

GitHub:
https://github.com/ASKE-hub

📄 License

This project is provided for portfolio and educational viewing purposes.

© 2026 ASKE-hub. All rights reserved.


## Reproducible snapshot cohort analysis

A dependency-free Python 3.12+ CLI now provides a reproducible aggregate analysis.
The original notebook and figures are preserved; their original source dataset is
still absent, so this does not certify a clean execution of that notebook.

Run the entirely synthetic example from the repository root:

~~~powershell
python -B -m paris_cohorts --input tests/fixtures/synthetic_listings.csv --output outputs/synthetic-cohorts.json --as-of 2026-12-19 --dataset-kind synthetic --currency EUR
python -B -m unittest discover -s tests -v
~~~

The seven-row fixture is invented test data, not Paris market observations. The
executed example accepts three rows, rejects three invalid Paris rows and
excludes one non-Paris row. Its 2014 cohort contains two listings belonging to
one synthetic host, with an arithmetic mean price of 150.00. These numbers verify
the software only and are not portfolio market findings.

For an authorized public dataset, replace the input and set --dataset-kind public,
the snapshot date and the input's actual three-letter currency. Nothing is
downloaded. Keep local data under ignored data/ and reports under outputs/;
do not commit downloaded listings or new notebook caches. No confidential data
is permitted. The provenance label is an operator declaration, not a license or
privacy certification.

Required CSV columns match the notebook: host_since (YYYY-MM-DD), city,
neighbourhood, accommodates and price. Optional host_id enables distinct-ID
counts. UTF-8 with an optional BOM is the default; --encoding ISO-8859-1 supports
the original notebook's file encoding. Prices must be finite, positive numeric
values no greater than 1e9, with no currency/thousands separators; accommodates
must be a positive whole number. Missing/invalid/future dates, invalid prices or
capacity, and empty neighbourhoods are counted with fixed rejection reasons.
Any NUL character in the decoded CSV, including headers and ignored fields,
rejects the entire input with `NUL_CHARACTER_IN_CSV` before report replacement.
Valid multibyte encodings remain supported; zero bytes in UTF-16 are not
themselves NUL characters.
The default input limit is 100,000 rows; --max-rows can select a lower limit
or an explicitly resource-reviewed value up to one million. Input files are capped
at 50 MiB; --max-bytes can lower that cap. The binary read is bounded to
cap+1 bytes, oversized input is rejected, and hashing/CSV parsing use the
same immutable byte snapshot even if the source is concurrently replaced.
This uses bounded in-memory bytes/text plus aggregation structures rather
than promising a streaming memory profile.

The JSON contains source SHA256, snapshot/date/currency metadata, quality counts,
neighbourhood price aggregates and host-start-year cohorts. Input rows, host
identifiers and local source paths are not written into the report. Outputs are
deterministic for identical input/options; input-overwriting is rejected.
Means use decimal arithmetic rounded to two places. Distinct host counts are
unknown (null) when any accepted group row lacks an ID; inconsistent host-start
dates for the same observed ID are separately flagged.

**Interpretation:** a listings snapshot grouped by host_since is a host-start
cohort view. Listing counts are not counts of new hosts. Observed distinct IDs
still reflect the hosts present in that snapshot, not every host active in that
historical year. Cohort prices are current snapshot prices grouped by start
date, not historical yearly prices. Neither this CLI nor a cohort comparison
establishes a causal regulation effect.

## Automated software checks

Public GitHub Actions runs bounded standard-library synthetic regression tests, the synthetic CLI example, and exact tracked PNG link checks on pull requests and main. It installs no packages, uses read-only repository permissions and cancels superseded runs. These checks validate software behavior and documentation assets; original notebook results remain unverified. CSV parsing rejects malformed quoting before publishing aggregates.
