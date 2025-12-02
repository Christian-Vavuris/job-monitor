import os
import logging
from openai import OpenAI

logger = logging.getLogger(__name__)

class JobExtractor:
    def __init__(self):
        self.api_key = os.getenv("OPENAI_API_KEY")
        self.client = None
        if self.api_key:
            self.client = OpenAI(api_key=self.api_key)
        else:
            logger.warning("OPENAI_API_KEY not found. Extraction will be limited.")

    def extract_details(self, job_data):
        """
        Extracts:
        - Company Name
        - Role Name
        - Concise itemized list of responsibilities
        - Link to job posting
        """
        company_name = job_data.get("employer_name", "Unknown Company")
        role_name = job_data.get("job_title", "Unknown Role")
        job_link = job_data.get("job_apply_link", job_data.get("job_url", "No link available"))
        description = job_data.get("job_description", "")

        responsibilities = []

        if self.client and description:
            try:
                response = self.client.chat.completions.create(
                    model="gpt-4o-mini", # Cost effective
                    messages=[
                        {"role": "system", "content": "You are a helpful assistant that extracts job responsibilities."},
                        {"role": "user", "content": f"Extract a concise, itemized list of the role's responsibilities from the following job description. Return ONLY the list items, starting with a dash. Keep it brief.\n\n{description[:4000]}"}
                    ],
                    max_tokens=300
                )
                content = response.choices[0].message.content.strip()
                # Split by lines and clean up
                responsibilities = [line.strip().lstrip('- ').strip() for line in content.split('\n') if line.strip()]
            except Exception as e:
                logger.error(f"LLM extraction failed: {e}")
                responsibilities = ["Could not extract responsibilities via LLM."]
        else:
            # Fallback if no LLM or empty description
            responsibilities = ["LLM extraction unavailable. Please check the job link for details."]

        return {
            "company": company_name,
            "role": role_name,
            "responsibilities": responsibilities,
            "link": job_link
        }
