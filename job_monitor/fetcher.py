import os
import requests
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class JobFetcher:
    def __init__(self):
        self.api_key = os.getenv("RAPIDAPI_KEY")
        self.api_host = "jsearch.p.rapidapi.com"
        self.base_url = "https://jsearch.p.rapidapi.com/search"

    def fetch_jobs(self, query="procurement in USA", days_posted=1, max_pages=10):
        """
        Fetch jobs with pagination to get all available results.
        max_pages: safety limit to avoid excessive API calls (default 10 pages = ~100 jobs)
        """
        if not self.api_key:
            logger.warning("RAPIDAPI_KEY not found. Cannot fetch jobs.")
            return []

        headers = {
            "X-RapidAPI-Key": self.api_key,
            "X-RapidAPI-Host": self.api_host
        }

        # Calculate date posted filter if needed, though JSearch has a 'date_posted' param
        # valid values: 'all', 'today', '3days', 'week', 'month'
        date_filter = 'today'
        if days_posted > 1:
            date_filter = '3days' # Approximation for weekend

        all_jobs = []
        page = 1

        while page <= max_pages:
            params = {
                "query": query,
                "page": str(page),
                "num_pages": "1",
                "date_posted": date_filter
            }

            try:
                logger.info(f"Fetching page {page}...")
                response = requests.get(self.base_url, headers=headers, params=params)
                response.raise_for_status()
                data = response.json()
                
                jobs = data.get("data", [])
                if not jobs:
                    # No more jobs available
                    logger.info(f"No more jobs found at page {page}. Total fetched: {len(all_jobs)}")
                    break
                
                all_jobs.extend(jobs)
                logger.info(f"Page {page}: fetched {len(jobs)} jobs (total so far: {len(all_jobs)})")
                
                page += 1
                
            except requests.exceptions.RequestException as e:
                logger.error(f"Error fetching page {page}: {e}")
                break

        return all_jobs
