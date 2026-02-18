"""
FBref scraper using Selenium (browser automation)
Avoids 403 blocks by using a real browser
"""

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
import pandas as pd
import time
from pathlib import Path
from tqdm import tqdm
import sys

sys.path.append(str(Path(__file__).parent.parent.parent))
from src.scraper.config import LEAGUES, STAT_TABLES, BASE_URL, RATE_LIMIT


class FBrefSeleniumScraper:
    """Scraper using Selenium to avoid blocking"""
    
    def __init__(self, output_dir="data/raw", headless=True):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.headless = headless
        self.driver = None
        
    def init_driver(self):
        """Initialize Chrome driver"""
        print("🌐 Starting Chrome browser...")
        
        chrome_options = Options()
        
        if self.headless:
            chrome_options.add_argument("--headless=new")  # Run in background
        
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        
        # Disable automation flags
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        
        service = Service(ChromeDriverManager().install())
        self.driver = webdriver.Chrome(service=service, options=chrome_options)
        
        # Execute script to hide webdriver property
        self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        print("✅ Browser ready\n")
    
    def close_driver(self):
        """Close the browser"""
        if self.driver:
            self.driver.quit()
            print("\n🔒 Browser closed")
    
    def scrape_table(self, url, wait_time=10):
        """
        Scrape page with Selenium and extract tables
        
        Args:
            url: Page URL
            wait_time: Seconds to wait for page load
            
        Returns:
            List of DataFrames (all tables on page)
        """
        try:
            self.driver.get(url)
            
            # Wait for page to load
            time.sleep(wait_time)
            
            # Get page source and parse with BeautifulSoup
            soup = BeautifulSoup(self.driver.page_source, 'lxml')
            
            # Find all tables
            tables = soup.find_all('table')
            
            if not tables:
                return None
            
            # Parse all tables with pandas
            dfs = []
            for table in tables:
                try:
                    df = pd.read_html(str(table))[0]
                    
                    # Handle multi-level columns
                    if isinstance(df.columns, pd.MultiIndex):
                        df.columns = ['_'.join(str(col).strip() for col in cols if col) 
                                     for cols in df.columns.values]
                    
                    # Clean column names
                    df.columns = df.columns.astype(str)
                    df.columns = df.columns.str.replace(r'\s+', '_', regex=True)
                    df.columns = df.columns.str.replace(r'[^\w_]', '', regex=True)
                    
                    dfs.append(df)
                    
                except Exception as e:
                    continue
            
            return dfs if dfs else None
            
        except Exception as e:
            print(f"  ❌ Error: {e}")
            return None
    
    def scrape_league_stats(self, league_key, stat_type):
        """
        Scrape a specific stat type for a league
        
        Args:
            league_key: Key from LEAGUES dict
            stat_type: Key from STAT_TABLES dict
            
        Returns:
            DataFrame or None
        """
        league = LEAGUES[league_key]
        
        # Build URL - FBref player stats pages
        base_url = f"{BASE_URL}/en/comps/{league['fbref_id']}/{league['season']}"
        
        # URL structure for player stats
        if stat_type == "stats":
            url = f"{base_url}/{league['season']}-{league['name'].replace(' ', '-')}-Stats"
        else:
            url = f"{base_url}/{stat_type}/{league['season']}-{league['name'].replace(' ', '-')}-Stats"
        
        # Scrape the page
        dfs = self.scrape_table(url, wait_time=5)
        
        if not dfs or len(dfs) == 0:
            return None
        
        # Usually the player stats table is the largest one
        df = max(dfs, key=len)
        
        # Add metadata
        df['league'] = league['name']
        df['country'] = league['country']
        df['season'] = league['season']
        df['stat_type'] = stat_type
        
        return df
    
    def scrape_all_leagues(self):
        """
        Scrape all Big 5 leagues
        
        Returns:
            dict of {league_key: {stat_type: DataFrame}}
        """
        self.init_driver()
        
        all_data = {}
        
        print("🚀 Starting FBref scrape - Big 5 Leagues")
        print("=" * 60)
        print("⏱️  This will take ~15-20 minutes (slow = safe)\n")
        
        try:
            for league_key in LEAGUES.keys():
                league = LEAGUES[league_key]
                print(f"\n📊 Scraping {league['name']}")
                
                league_data = {}
                
                for stat_type, stat_name in tqdm(STAT_TABLES.items(), 
                                                 desc=f"  {league['name']}", 
                                                 ncols=80):
                    df = self.scrape_league_stats(league_key, stat_type)
                    
                    if df is not None and not df.empty:
                        league_data[stat_type] = df
                    
                    # Rate limiting - be extra cautious
                    time.sleep(RATE_LIMIT + 2)  # 5 seconds between requests
                
                all_data[league_key] = league_data
                
                # Extra pause between leagues
                print(f"  ✅ {league['name']} complete. Pausing 10s...")
                time.sleep(10)
                
        finally:
            self.close_driver()
        
        return all_data
    
    def save_to_parquet(self, data, filename_prefix="fbref"):
        """Save scraped data to Parquet files"""
        print("\n💾 Saving data to Parquet...")
        
        saved_files = []
        
        for stat_type in STAT_TABLES.keys():
            dfs_to_combine = []
            
            for league_key, league_data in data.items():
                if stat_type in league_data:
                    dfs_to_combine.append(league_data[stat_type])
            
            if dfs_to_combine:
                combined_df = pd.concat(dfs_to_combine, ignore_index=True)
                
                # Remove completely empty columns
                combined_df = combined_df.dropna(axis=1, how='all')
                
                output_file = self.output_dir / f"{filename_prefix}_{stat_type}_2024_2025.parquet"
                combined_df.to_parquet(output_file, index=False)
                
                saved_files.append(output_file.name)
                print(f"  ✅ {output_file.name} ({len(combined_df)} rows, {len(combined_df.columns)} cols)")
        
        print(f"\n✨ Saved {len(saved_files)} files successfully!")
        return saved_files


def main():
    """Run the scraper"""
    print("\n" + "="*60)
    print("  FBREF SCRAPER v2.0 (Selenium)")
    print("="*60 + "\n")
    
    # Create scraper (headless=True runs in background, False shows browser)
    scraper = FBrefSeleniumScraper(headless=True)
    
    # Scrape all leagues
    data = scraper.scrape_all_leagues()
    
    # Save to Parquet
    saved = scraper.save_to_parquet(data)
    
    print("\n" + "=" * 60)
    print("🎉 Scraping complete!")
    print(f"📁 Files saved to: data/raw/")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()