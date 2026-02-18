"""
FBref scraper configuration
Big 5 leagues for 2024-25 season
"""

LEAGUES = {
    "Premier-League": {
        "name": "Premier League",
        "country": "England",
        "fbref_id": "9",
        "season": "2024-2025"
    },
    "La-Liga": {
        "name": "La Liga",
        "country": "Spain",
        "fbref_id": "12",
        "season": "2024-2025"
    },
    "Serie-A": {
        "name": "Serie A",
        "country": "Italy",
        "fbref_id": "11",
        "season": "2024-2025"
    },
    "Bundesliga": {
        "name": "Bundesliga",
        "country": "Germany",
        "fbref_id": "20",
        "season": "2024-2025"
    },
    "Ligue-1": {
        "name": "Ligue 1",
        "country": "France",
        "fbref_id": "13",
        "season": "2024-2025"
    }
}

# Stat categories to scrape
STAT_TABLES = {
    "stats": "Standard Stats",
    "shooting": "Shooting",
    "passing": "Passing",
    "passing_types": "Pass Types",
    "gca": "Goal and Shot Creation",
    "defense": "Defensive Actions",
    "possession": "Possession",
    "playingtime": "Playing Time",
    "misc": "Miscellaneous Stats"
}

# Base URL
BASE_URL = "https://fbref.com"

# Request headers to avoid bot detection
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

# Rate limiting (seconds between requests)
RATE_LIMIT = 3