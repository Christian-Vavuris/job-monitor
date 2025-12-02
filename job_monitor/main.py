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

        # 1. Fetch Jobs
        logger.info("Fetching procurement jobs...")
        jobs = fetcher.fetch_jobs(query="procurement", days_posted=1)
        logger.info(f"Found {len(jobs)} potential jobs.")

        if not jobs:
            logger.info("No new jobs found.")
            return

        # 2. Extract and Filter
        logger.info("Extracting details...")
        processed_jobs = []
        for job in jobs:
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

        # 3. Notify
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
