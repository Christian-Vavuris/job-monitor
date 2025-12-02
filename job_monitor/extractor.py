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

    def should_include_job(self, job_data):
        """
        Quick LLM check to determine if job meets criteria:
        - NOT a government job (schools/non-profits OK)
        - IS indirect procurement (software, support, operations - NOT COGS/raw materials)
        
        Returns: (should_include: bool, reason: str)
        """
        if not self.client:
            logger.warning("No OpenAI client. Accepting all jobs by default.")
            return True, "No LLM available"
        
        company_name = job_data.get("employer_name", "Unknown")
        role_name = job_data.get("job_title", "Unknown Role")
        description = job_data.get("job_description", "")
        
        if not description:
            return False, "No job description available"
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a job filtering assistant. Answer with YES or NO followed by brief reasoning."},
                    {"role": "user", "content": f"""Analyze this job posting and answer TWO questions:

1. Is this a GOVERNMENT job? (Federal, state, local government employee positions)
   - Schools and non-profits are NOT considered government
   - Government contractors/vendors are NOT considered government employees
   
2. Is this INDIRECT procurement? (Buying software, IT, office supplies, services that support operations)
   - EXCLUDE if it's direct procurement (raw materials, COGS, manufacturing inputs, production goods)
   - INCLUDE if it's buying things that help the company run (SaaS, equipment, consulting, etc.)

Company: {company_name}
Role: {role_name}
Description: {description[:2000]}

Format your response EXACTLY as:
GOVERNMENT: [YES or NO]
INDIRECT: [YES or NO]
REASON: [One sentence explanation]"""}
                ],
                max_tokens=150
            )
            
            content = response.choices[0].message.content.strip()
            
            # Parse response
            is_government = False
            is_indirect = False
            reason = "Unknown"
            
            for line in content.split('\n'):
                if line.startswith('GOVERNMENT:'):
                    is_government = 'YES' in line.upper()
                elif line.startswith('INDIRECT:'):
                    is_indirect = 'YES' in line.upper()
                elif line.startswith('REASON:'):
                    reason = line.replace('REASON:', '').strip()
            
            # Include if: NOT government AND IS indirect
            should_include = (not is_government) and is_indirect
            
            if not should_include:
                if is_government:
                    reason = f"Excluded: Government job - {reason}"
                elif not is_indirect:
                    reason = f"Excluded: Direct procurement/COGS - {reason}"
            else:
                reason = f"Included: {reason}"
            
            logger.info(f"Filter result for '{role_name}': {should_include} ({reason})")
            return should_include, reason
            
        except Exception as e:
            logger.error(f"Filtering failed for {role_name}: {e}")
            # On error, include the job to avoid false negatives
            return True, f"Filter error - included by default"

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
