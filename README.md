# Scout IQ — Elite Football Performance Analytics

A data-driven platform identifying the best performers across Europe's top 5 leagues.

## Philosophy

Football isn't just goals. Every position has unique excellence markers. We capture what makes each player elite.

## Current Status

**Phase 1:** Data Intake & Analysis Engine (In Progress)

- [x] Project structure
- [ ] FBref scraper (Big 5 leagues, 2024-25 season)
- [ ] Player name normalization
- [ ] Position classification
- [ ] Metrics calculation (per-90, percentiles)
- [ ] Position-specific rankings
- [ ] Player profiling (roles, styles, similarity)

## Tech Stack

- **Data Source:** FBref (free, comprehensive)
- **Storage:** Parquet files (lightweight, fast)
- **Analysis:** Python (pandas, numpy, scikit-learn)
- **Output:** JSON (for future UI)

## Setup
```bash
# Create virtual environment
python -m venv .venv
.\.venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run scraper (once implemented)
python src/scraper/fbref.py
```

## Data Flow
```
FBref → scraper → raw CSVs/Parquet → cleaner → processed Parquet → analysis → JSON exports
```

## Next Steps

1. Build FBref scraper for current season
2. Normalize player names across leagues
3. Calculate position-specific metrics
4. Generate rankings and profiles

---

**License:** MIT  
**Author:** Sanath Harish