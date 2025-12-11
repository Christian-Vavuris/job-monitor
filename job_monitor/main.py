import os
import logging
from dotenv import load_dotenv
from fetcher import JobFetcher
from extractor import JobExtractor
from notifier import JobNotifier

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def main():
    # Load environment variables
    load_dotenv()
    
    # Check for dry run mode
    dry_run = os.getenv('DRY_RUN', 'false').lower() == 'true'
    if dry_run:
        logger.info("Running in DRY RUN mode")

    try:
        # Initialize components
        fetcher = JobFetcher()
        extractor = JobExtractor()
        notifier = JobNotifier()

        # 1. Fetch ALL Jobs (with pagination)
        logger.info("Fetching procurement jobs...")
        jobs = fetcher.fetch_jobs(query="procurement in USA", days_posted=1)
        logger.info(f"Found {len(jobs)} total jobs from API.")

        if not jobs:
            logger.info("No new jobs found.")
            return

        # 2. Filter Jobs (quick LLM check)
        logger.info("Filtering jobs for relevance...")
        filtered_jobs = []
        for job in jobs:
            try:
                should_include, reason = extractor.should_include_job(job)
                if should_include:
                    filtered_jobs.append(job)
            except Exception as e:
                logger.error(f"Error filtering job {job.get('job_id', 'unknown')}: {e}")

        logger.info(f"After filtering: {len(filtered_jobs)} out of {len(jobs)} jobs match criteria.")

        if not filtered_jobs:
            logger.info("No relevant jobs found after filtering.")
            return

        # 3. Extract Details (full LLM extraction)
        logger.info("Extracting details for filtered jobs...")
        processed_jobs = []
        for job in filtered_jobs:
            try:
                details = extractor.extract_details(job)
                if details:
                    processed_jobs.append(details)
            except Exception as e:
                logger.error(f"Error extracting details for job {job.get('job_id', 'unknown')}: {e}")

        logger.info(f"Successfully processed {len(processed_jobs)} jobs.")

        if not processed_jobs:
            logger.info("No relevant jobs to report after extraction.")
            return

        # 4. Notify
        logger.info("Sending notification...")
        if dry_run:
            logger.info("Dry run: Skipping email. Here is the content:")
            print(notifier.format_email(processed_jobs))
        else:
            notifier.send_email(processed_jobs)
            logger.info("Email sent successfully.")

    except Exception as e:
        logger.critical(f"An unexpected error occurred: {e}", exc_info=True)
        raise

if __name__ == "__main__":
    main()
