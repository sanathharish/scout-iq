"""
FBref scraper for Big 5 European leagues
Scrapes all player stats for current season
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
from pathlib import Path
from tqdm import tqdm
import sys

# Add parent directory to path to import config
sys.path.append(str(Path(__file__).parent.parent.parent))
from src.scraper.config import LEAGUES, STAT_TABLES, BASE_URL, HEADERS, RATE_LIMIT


class FBrefScraper:
    """Scraper for FBref player statistics"""
    
    def __init__(self, output_dir="data/raw"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        
    def get_league_url(self, league_id, season="2024-2025"):
        """Construct FBref league stats URL"""
        return f"{BASE_URL}/en/comps/{league_id}/{season}/{season}-{LEAGUES[list(LEAGUES.keys())[0]]['name'].replace(' ', '-')}-Stats"
    
    def scrape_table(self, url, table_id):
        """
        Scrape a single stats table from FBref
        
        Args:
            url: Page URL
            table_id: HTML table ID to scrape
            
        Returns:
            pandas DataFrame or None if table not found
        """
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'lxml')
            
            # Find the table
            table = soup.find('table', {'id': table_id})
            
            if not table:
                print(f"  ⚠️  Table {table_id} not found")
                return None
            
            # Parse table
            df = pd.read_html(str(table))[0]
            
            # Handle multi-level columns
            if isinstance(df.columns, pd.MultiIndex):
                # Flatten column names
                df.columns = ['_'.join(col).strip() if col[1] else col[0] 
                             for col in df.columns.values]
            
            # Clean up column names
            df.columns = df.columns.str.replace(r'\s+', '_', regex=True)
            df.columns = df.columns.str.replace(r'[^\w_]', '', regex=True)
            
            return df
            
        except requests.RequestException as e:
            print(f"  ❌ Request failed: {e}")
            return None
        except Exception as e:
            print(f"  ❌ Error parsing table: {e}")
            return None
    
    def scrape_league(self, league_key):
        """
        Scrape all stat tables for a league
        
        Args:
            league_key: Key from LEAGUES dict (e.g., 'Premier-League')
            
        Returns:
            dict of {stat_type: DataFrame}
        """
        league = LEAGUES[league_key]
        print(f"\n📊 Scraping {league['name']} ({league['season']})")
        
        base_url = f"{BASE_URL}/en/comps/{league['fbref_id']}/{league['season']}"
        
        results = {}
        
        for stat_type, stat_name in tqdm(STAT_TABLES.items(), desc=f"  {league['name']}", ncols=80):
            # Construct URL for this stat type
            url = f"{base_url}/{stat_type}/{league['season']}-{league['name'].replace(' ', '-')}-Stats"
            
            # Table ID pattern on FBref
            table_id = f"stats_{stat_type}_squads_standard"
            if stat_type == "stats":
                table_id = "stats_standard"
            
            # Scrape the table
            df = self.scrape_table(url, table_id)
            
            if df is not None and not df.empty:
                # Add metadata columns
                df['league'] = league['name']
                df['country'] = league['country']
                df['season'] = league['season']
                df['stat_type'] = stat_type
                
                results[stat_type] = df
            
            # Rate limiting - be nice to FBref servers
            time.sleep(RATE_LIMIT)
        
        return results
    
    def scrape_all_leagues(self):
        """
        Scrape all Big 5 leagues
        
        Returns:
            dict of {league_key: {stat_type: DataFrame}}
        """
        all_data = {}
        
        print("🚀 Starting FBref scrape - Big 5 Leagues\n")
        print("=" * 60)
        
        for league_key in LEAGUES.keys():
            league_data = self.scrape_league(league_key)
            all_data[league_key] = league_data
            
        return all_data
    
    def save_to_parquet(self, data, filename_prefix="fbref"):
        """
        Save scraped data to Parquet files
        
        Args:
            data: dict from scrape_all_leagues()
            filename_prefix: prefix for output files
        """
        print("\n💾 Saving data to Parquet...")
        
        # Combine all leagues for each stat type
        for stat_type in STAT_TABLES.keys():
            dfs_to_combine = []
            
            for league_key, league_data in data.items():
                if stat_type in league_data:
                    dfs_to_combine.append(league_data[stat_type])
            
            if dfs_to_combine:
                combined_df = pd.concat(dfs_to_combine, ignore_index=True)
                
                output_file = self.output_dir / f"{filename_prefix}_{stat_type}_{LEAGUES[list(LEAGUES.keys())[0]]['season'].replace('-', '_')}.parquet"
                combined_df.to_parquet(output_file, index=False)
                
                print(f"  ✅ Saved {output_file.name} ({len(combined_df)} rows)")
        
        print("\n✨ All data saved successfully!")
    
    def save_to_csv(self, data, filename_prefix="fbref"):
        """
        Save scraped data to CSV files (alternative format)
        
        Args:
            data: dict from scrape_all_leagues()
            filename_prefix: prefix for output files
        """
        print("\n💾 Saving data to CSV...")
        
        for stat_type in STAT_TABLES.keys():
            dfs_to_combine = []
            
            for league_key, league_data in data.items():
                if stat_type in league_data:
                    dfs_to_combine.append(league_data[stat_type])
            
            if dfs_to_combine:
                combined_df = pd.concat(dfs_to_combine, ignore_index=True)
                
                output_file = self.output_dir / f"{filename_prefix}_{stat_type}_{LEAGUES[list(LEAGUES.keys())[0]]['season'].replace('-', '_')}.csv"
                combined_df.to_csv(output_file, index=False)
                
                print(f"  ✅ Saved {output_file.name}")
        
        print("\n✨ All data saved successfully!")


def main():
    """Run the scraper"""
    scraper = FBrefScraper()
    
    # Scrape all leagues
    data = scraper.scrape_all_leagues()
    
    # Save to Parquet (recommended - smaller, faster)
    scraper.save_to_parquet(data)
    
    # Optionally also save to CSV for easy viewing
    # scraper.save_to_csv(data)
    
    print("\n" + "=" * 60)
    print("🎉 Scraping complete! Check data/raw/ folder")


if __name__ == "__main__":
    main()