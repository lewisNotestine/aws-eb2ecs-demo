#!/usr/bin/env python3
"""
AWS ECS Fargate Worker for EventBridge Events
Processes events from EventBridge that trigger this ECS task.
"""

import json
import logging
import os
import sys
from typing import Dict, Any, Optional

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


class EventBridgeWorker:
    """Worker that processes EventBridge events passed to ECS Task."""

    def __init__(self):
        """Initialize the worker."""
        self.event_data = self._load_event_data()

    def _load_event_data(self) -> Optional[Dict[str, Any]]:
        """
        Load event data from environment variables.
        EventBridge can pass the event to ECS via the INPUT_TRANSFORMER
        which sets individual environment variables or a single EVENT_DATA variable.
        """
        # Check for individual environment variables (from existing EventBridge rule)
        run_id = os.environ.get("RUN_ID")
        partition_id = os.environ.get("PARTITION_ID")

        if run_id and partition_id:
            # Construct event structure from individual env vars
            logger.info(
                "Loading event data from RUN_ID and PARTITION_ID environment variables"
            )
            return {
                "detail": {"runId": run_id, "partitionId": partition_id},
                "source": "your.custom.event.source",
            }

        # if not found print env variables for debugging
        for key, value in os.environ.items():
            logger.info(f"Env Var: {key}={value}")

        # Alternative: Check if event is passed via stdin
        if not sys.stdin.isatty():
            try:
                stdin_data = sys.stdin.read()
                if stdin_data:
                    logger.info("Loading event data from stdin")
                    return json.loads(stdin_data)
            except json.JSONDecodeError as e:
                logger.warning(f"Failed to parse stdin data: {e}")

        logger.warning(
            "No event data found in RUN_ID/PARTITION_ID, EVENT_DATA, or stdin"
        )
        return None

    def process_event(self) -> bool:
        """
        Process the EventBridge event.

        Returns:
            bool: True if processing was successful, False otherwise
        """
        if not self.event_data:
            logger.warning("No event data to process")
            return True

        try:
            # Extract event details
            detail = self.event_data.get("detail", {})
            source = self.event_data.get("source", "unknown")
            event_time = self.event_data.get("time", "unknown")

            # Extract custom fields from the event pattern
            run_id = detail.get("runId")
            PARTITION_ID = detail.get("partitionId")

            logger.info("=" * 80)
            logger.info("Processing EventBridge Event")
            logger.info("=" * 80)
            logger.info(f"Source: {source}")
            logger.info(f"Event Time: {event_time}")
            logger.info(f"Run ID: {run_id}")
            logger.info(f"Partition ID: {PARTITION_ID}")
            logger.info(f"Full event detail: {json.dumps(detail, indent=2)}")
            logger.info("=" * 80)

            # Perform your actual processing here
            result = self._do_work(run_id, PARTITION_ID, detail)

            if result:
                logger.info("✓ Event processed successfully")
                return True
            else:
                logger.error("✗ Event processing failed")
                return False

        except Exception as e:
            logger.error(f"Error processing event: {e}", exc_info=True)
            return False

    def _do_work(self, run_id: str, PARTITION_ID: str, detail: Dict[str, Any]) -> bool:
        """
        Perform the actual work based on the event data.

        Args:
            run_id: The run identifier from the event
            PARTITION_ID: The partition identifier from the event
            detail: Full event detail object

        Returns:
            bool: True if work completed successfully
        """
        # TODO: Implement your actual business logic here
        logger.info(f"Starting work for runId={run_id}, partitionId={PARTITION_ID}")

        # Example: Simulate some work
        import time

        logger.info("Simulating work...")
        time.sleep(2)

        # Example: Process based on the IDs
        logger.info(f"Processing data for partition {PARTITION_ID} in run {run_id}")

        # Add your actual logic here:
        # - Query databases
        # - Process files from S3
        # - Call other AWS services
        # - Perform computations
        # etc.

        logger.info("Work completed successfully")
        return True


def main():
    """Main entry point for the worker."""
    logger.info("Starting EventBridge ECS Worker")
    logger.info(f"Environment: {os.environ.get('ENVIRONMENT', 'development')}")

    # Create worker instance
    worker = EventBridgeWorker()

    # Process the event
    success = worker.process_event()

    # Exit with appropriate code
    if success:
        logger.info("Worker completed successfully")
        sys.exit(0)
    else:
        logger.error("Worker did not process successfully")
        sys.exit(1)


if __name__ == "__main__":
    main()
