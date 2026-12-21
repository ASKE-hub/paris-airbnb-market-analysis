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
