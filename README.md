# r/loseit Personality Detection — Data Collection Pipeline

## Project Overview

This project analyzes Reddit user behavior and personality traits within the r/loseit subreddit community. The goal was to understand how user personality types, as classified by the Myers-Briggs Type Indicator (MBTI), influence post engagement and content quality within a weight-loss support community.

The work was completed as part of academic research at Indiana University, Bloomington.

A full report of the findings, including topic classification, personality detection methodology, and engagement analysis, is available in `FADS_rloseit_Report.pdf`.

---

## Pipeline Overview

The data collection and processing pipeline utilizes a shared utility module and consists of four main stages:

```
Core Engine: reddit_io_utils.py
Shared utility functions for decompression, I/O operations, and logging.

Stage 1: process_file.py
Extract full post and comment data from compressed Reddit archive files
→ Output: loseit_submissions23.csv, loseit_comments23.csv

Stage 2: process_usernames.py
Extract unique usernames from a target month (May 2023)
→ Output: May_usernames.csv

Stage 3: fetch_user_profiles.py
Query Reddit API via PRAW to collect user profile attributes
→ Output: user_details.csv

Stage 4: eda_analysis.ipynb
Exploratory data analysis and statistical visualization
→ Output: Monthly distributions, score analysis, visualizations
```

---

## File Descriptions

### `reddit_io_utils.py`
The core engine of the pipeline. It handles the heavy lifting of reading and decoding zstandard-compressed (`.zst`) Reddit data dumps, writing standardized JSON/CSV outputs, and configuring rotating file loggers. Built to enforce DRY (Don't Repeat Yourself) principles across the extraction scripts.

### `process_file.py`
Extracts and processes full post and comment data from the compressed archives. Applies date range filtering (January to December 2023) and outputs structured CSV files containing post metadata including scores, titles, authors, and body text. 

### `process_usernames.py`
A targeted variant of the extraction script focused on isolating unique usernames from a specific time window (May 2023). The output is used as the foundational input for the PRAW API scraping stage to collect user profile attributes.

### `fetch_user_profiles.py`
Uses the PRAW (Python Reddit API Wrapper) library to query Reddit's API and collect user profile data for the extracted usernames. Collects attributes including karma scores, account age, moderation status, and verification status. Includes robust error handling to gracefully skip deleted, suspended, or private accounts.

> **Note:** API credentials have been secured using environment variables. To run locally, set the following:
> ```
> REDDIT_CLIENT_ID=your_client_id
> REDDIT_CLIENT_SECRET=your_client_secret
> ```

### `eda_analysis.ipynb`
Jupyter Notebook containing the exploratory data analysis of the extracted Reddit post data. Includes monthly post frequency distributions, score distributions with log transformation to handle right-skewed data, boxplot visualizations by month, and KDE density plots. Identifies patterns in posting behavior and engagement across the 2023 calendar year.

### `FADS_rloseit_Report.pdf`
Full project report documenting the complete methodology including topic classification using LDA, personality detection using a fine-tuned BERT classifier, and analysis of how MBTI personality types correlate with post engagement in the r/loseit community.

> **Note:** The personality classification and topic modeling code is not included in this repository as it was developed as part of a supervised academic research project. The methodology and results are fully documented in the report above.

---

## Data Sources

- **Reddit Post and Comment Data:** Sourced from a publicly available academic archive of historical Reddit data containing the top 40,000 subreddits. Files are in compressed `.zst` format (zstandard compression).
- **User Profile Data:** Collected via the Reddit API using PRAW for users active in May 2023.

---

## Technical Stack

| Tool | Purpose |
|---|---|
| Python | Core scripting and data processing |
| PRAW | Reddit API integration for user profile collection |
| zstandard | Decompression of large-scale Reddit archive files |
| Pandas | Data manipulation and analysis |
| Matplotlib / Seaborn | Statistical visualization |
| Jupyter Notebook | Interactive data exploration and EDA visualization |
| JSON / CSV | Data storage and interchange |

---

## Key Findings

- Full year of r/loseit data collected: approximately 58,000+ posts and 750,000+ comments across 2023
- 12 dominant discussion topics identified through LDA topic modeling
- INFP and INTP personality types dominate high-scoring posts, aligning with the community's focus on emotional support and practical weight-loss advice
- Post scores are highly right-skewed, requiring log transformation for meaningful visual analysis
- Detailed findings available in the accompanying report

---

## Notes on Data Privacy

- No personally identifiable information beyond publicly available Reddit usernames is stored
- All data was collected from public Reddit posts in accordance with Reddit's API terms of service
- Deleted usernames are automatically filtered out during the extraction process