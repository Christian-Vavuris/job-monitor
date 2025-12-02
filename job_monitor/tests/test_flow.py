import unittest
from unittest.mock import MagicMock, patch
import sys
import os

# Add parent directory to path to import modules
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from fetcher import JobFetcher
from extractor import JobExtractor
from notifier import JobNotifier

class TestJobMonitor(unittest.TestCase):

    @patch('fetcher.requests.get')
    def test_fetcher_success(self, mock_get):
        # Mock API response
        mock_response = MagicMock()
        mock_response.json.return_value = {
            "data": [{"job_id": "1", "job_title": "Procurement Manager"}]
        }
        mock_get.return_value = mock_response

        fetcher = JobFetcher()
        fetcher.api_key = "dummy_key" # Force key to be present
        jobs = fetcher.fetch_jobs()
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]['job_title'], "Procurement Manager")

    @patch('extractor.OpenAI')
    def test_extractor_llm(self, mock_openai):
        # Mock OpenAI response
        mock_client = MagicMock()
        mock_completion = MagicMock()
        mock_completion.choices[0].message.content = "- Manage vendors\n- Negotiate contracts"
        mock_client.chat.completions.create.return_value = mock_completion
        mock_openai.return_value = mock_client

        extractor = JobExtractor()
        # Manually inject client since __init__ checks env var
        extractor.client = mock_client
        
        job_data = {
            "employer_name": "Acme Corp",
            "job_title": "Buyer",
            "job_description": "Do stuff.",
            "job_apply_link": "http://example.com"
        }
        
        details = extractor.extract_details(job_data)
        self.assertEqual(details['company'], "Acme Corp")
        self.assertEqual(len(details['responsibilities']), 2)
        self.assertEqual(details['responsibilities'][0], "Manage vendors")

    def test_notifier_format(self):
        notifier = JobNotifier()
        jobs = [{
            "company": "Acme",
            "role": "Buyer",
            "responsibilities": ["Buy things"],
            "link": "http://example.com"
        }]
        html = notifier.format_email(jobs)
        self.assertIn("Acme", html)
        self.assertIn("Buy things", html)

if __name__ == '__main__':
    unittest.main()
