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
        - Top 3-4 key responsibilities
        - Role type (IC or Management)
        - Link to job posting
        """
        company_name = job_data.get("employer_name", "Unknown Company")
        role_name = job_data.get("job_title", "Unknown Role")
        job_link = job_data.get("job_apply_link", job_data.get("job_url", "No link available"))
        description = job_data.get("job_description", "")

        responsibilities = []
        role_type = "Unknown"

        if self.client and description:
            try:
                response = self.client.chat.completions.create(
                    model="gpt-4o-mini", # Cost effective
                    messages=[
                        {"role": "system", "content": "You are a helpful assistant that analyzes job postings."},
                        {"role": "user", "content": f"""Analyze this job description and provide:
1. The top 3-4 MOST IMPORTANT responsibilities (return as a list with dashes)
2. Whether this is an Individual Contributor (IC) or Management role

Format your response EXACTLY like this:
ROLE_TYPE: [IC or Management]
RESPONSIBILITIES:
- First responsibility
- Second responsibility
- Third responsibility

Job Description:
{description[:4000]}"""}
                    ],
                    max_tokens=300
                )
                content = response.choices[0].message.content.strip()
                
                # Parse the response
                lines = content.split('\n')
                for i, line in enumerate(lines):
                    if line.startswith('ROLE_TYPE:'):
                        role_type = line.replace('ROLE_TYPE:', '').strip()
                    elif line.strip().startswith('-'):
                        responsibilities.append(line.strip().lstrip('- ').strip())
                
                # Limit to 4 responsibilities
                responsibilities = responsibilities[:4]
                
            except Exception as e:
                logger.error(f"LLM extraction failed: {e}")
                responsibilities = ["Could not extract responsibilities via LLM."]
                role_type = "Unknown"
        else:
            # Fallback if no LLM or empty description
            responsibilities = ["LLM extraction unavailable. Please check the job link for details."]
            role_type = "Unknown"

        return {
            "company": company_name,
            "role": role_name,
            "role_type": role_type,
            "responsibilities": responsibilities,
            "link": job_link
        }
