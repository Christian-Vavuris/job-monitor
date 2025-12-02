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

    def fetch_jobs(self, query="procurement", days_posted=1):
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

        params = {
            "query": query,
            "page": "1",
            "num_pages": "1", # Free tier limit caution
            "date_posted": date_filter
        }

        try:
            response = requests.get(self.base_url, headers=headers, params=params)
            response.raise_for_status()
            data = response.json()
            
            return data.get("data", [])
        except requests.exceptions.RequestException as e:
            logger.error(f"Error fetching jobs: {e}")
            return []
