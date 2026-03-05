import os
import pandas as pd
import logging
from src.scraper_crunchyroll import CrunchyrollScraper
from src.logger import get_logger
from config.paths_config import *

logger = get_logger(__name__)

class UnifiedDataPipeline:
    def __init__(self):
        self.scraper = CrunchyrollScraper()
        self.output_dir = os.path.join("artifacts", "processed")
        os.makedirs(self.output_dir, exist_ok=True)
        self.final_csv = os.path.join(self.output_dir, "unified_rag_data.csv")

    def run(self):
        logger.info("Starting Unified data pipeline...")
        
        # 1. Scrape Crunchyroll
        logger.info("Scraping Crunchyroll data...")
        scraped_data = self.scraper.scrape_popular_anime()
        # For a few items, get synopsis
        for item in scraped_data[:20]: # Limited for demo/speed
            syn = self.scraper.get_synopsis(item["link"])
            if syn:
                item["synopsis"] = syn
            time_wait = 1
            import time
            time.sleep(time_wait)
        
        df_scraped = pd.DataFrame(scraped_data)
        
        # 2. Load Local CSV
        logger.info("Loading local anime data...")
        local_csv = os.path.join("data", "anime_with_synopsis.csv")
        if os.path.exists(local_csv):
            df_local = pd.read_csv(local_csv)
            # Rename columns to match
            df_local = df_local.rename(columns={
                "Name": "name", 
                "sypnopsis": "synopsis"
            })
            df_local["source"] = "local_csv"
            df_local["link"] = "N/A"
        else:
            logger.warning(f"Local CSV not found at {local_csv}")
            df_local = pd.DataFrame()

        # 3. Merge
        logger.info("Merging datasets...")
        df_unified = pd.concat([df_scraped, df_local], ignore_index=True)
        
        # 4. Clean
        df_unified = df_unified.dropna(subset=["synopsis"])
        df_unified = df_unified[df_unified["synopsis"].str.strip() != ""]
        
        # 5. Save
        df_unified.to_csv(self.final_csv, index=False)
        logger.info(f"Unified data saved to {self.final_csv}. Total records: {len(df_unified)}")
        return self.final_csv

if __name__ == "__main__":
    pipeline = UnifiedDataPipeline()
    pipeline.run()
