import requests
from bs4 import BeautifulSoup
import pandas as pd
import logging
import os
import time

logger = logging.getLogger(__name__)

class CrunchyrollScraper:
    def __init__(self, base_url="https://www.crunchyroll.com"):
        self.base_url = base_url
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }

    def scrape_popular_anime(self, max_pages=1):
        """
        Scrapes popular anime titles and links from Crunchyroll.
        Note: Crunchyroll uses a lot of dynamic loading, so this might need adjustment.
        """
        anime_data = []
        
        # This is a simplified version. Real Crunchyroll scraping often needs Selenium 
        # but let's try to get what we can from the browse page if it holds info.
        # Alternatively, we search for specific tags.
        
        url = f"{self.base_url}/videos/popular"
        logger.info(f"Scraping popular anime from {url}")
        
        try:
            response = requests.get(url, headers=self.headers)
            if response.status_code != 200:
                logger.error(f"Failed to fetch {url}, status: {response.status_code}")
                return []
            
            soup = BeautifulSoup(response.content, "html.parser")
            
            # This selector is speculative based on common patterns; Crunchyroll often changes structure.
            # In a real scenario, we'd use the browser subagent to get the exact selector.
            # Let's assume a standard card structure for now or look for 'a' tags with specific classes.
            
            cards = soup.find_all("div", class_="erc-browse-card")
            if not cards:
                # Try another common pattern
                cards = soup.find_all("a", class_="browse-card")
            
            for card in cards:
                title_tag = card.find("h4") or card.find("span", class_="series-title")
                link_tag = card.find("a")
                
                if title_tag and link_tag:
                    title = title_tag.get_text(strip=True)
                    link = link_tag.get("href")
                    if not link.startswith("http"):
                        link = f"{self.base_url}{link}"
                    
                    anime_data.append({
                        "name": title,
                        "link": link,
                        "source": "crunchyroll"
                    })
            
            logger.info(f"Found {len(anime_data)} anime from Crunchyroll popular list.")
            return anime_data
            
        except Exception as e:
            logger.error(f"Error scraping Crunchyroll: {e}")
            return []

    def get_synopsis(self, anime_url):
        """Fetches synopsis for a specific anime link."""
        try:
            response = requests.get(anime_url, headers=self.headers)
            if response.status_code != 200:
                return ""
            
            soup = BeautifulSoup(response.content, "html.parser")
            # Potential selectors for synopsis
            synopsis_tag = soup.find("p", class_="description") or soup.find("div", class_="series-description")
            if synopsis_tag:
                return synopsis_tag.get_text(strip=True)
            return ""
        except Exception:
            return ""

    def save_to_csv(self, data, filepath):
        df = pd.DataFrame(data)
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        df.to_csv(filepath, index=False)
        logger.info(f"Saved {len(data)} items to {filepath}")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    scraper = CrunchyrollScraper()
    data = scraper.scrape_popular_anime()
    # For demo, just get synopsis for the first 5
    for item in data[:5]:
        item["synopsis"] = scraper.get_synopsis(item["link"])
        time.sleep(1) # Be nice
    
    scraper.save_to_csv(data, "data/crunchyroll_anime.csv")
