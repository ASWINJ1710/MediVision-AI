
import time
import logging

from django.core.management.base import BaseCommand
from django.db import close_old_connections

from apps.hospital_operations.models import HospitalOperationsAnalysis


logger = logging.getLogger(__name__)


class Command(BaseCommand):

    help = "Process queued hospital operation videos."

    def add_arguments(self, parser):
        parser.add_argument(
            "--once",
            action="store_true",
            help="Process available videos once and exit.",
        )

        parser.add_argument(
            "--interval",
            type=float,
            default=2.0,
            help="Seconds between queue checks.",
        )

    def handle(self, *args, **options):

        run_once = options["once"]
        interval = max(0.5, options["interval"])

        self.stdout.write(
            self.style.SUCCESS("MediVision AI video worker started.")
        )

        while True:

            close_old_connections()

            analysis_id = self.claim_next_analysis()

            if analysis_id is None:

                if run_once:
                    self.stdout.write("No queued videos found.")
                    break

                time.sleep(interval)
                continue

            self.process_analysis(analysis_id)

            if run_once:
                break

    def claim_next_analysis(self):

        # Atomically claim one queued crowd-queue analysis.
        candidate = (
            HospitalOperationsAnalysis.objects
            .filter(
                feature=HospitalOperationsAnalysis.Feature.CROWD_QUEUE,
                status=HospitalOperationsAnalysis.Status.QUEUED,
            )
            .order_by("created_at")
            .first()
        )

        if candidate is None:
            return None

        updated = (
            HospitalOperationsAnalysis.objects
            .filter(
                pk=candidate.pk,
                status=HospitalOperationsAnalysis.Status.QUEUED,
            )
            .update(
                status=HospitalOperationsAnalysis.Status.PROCESSING,
                error_message="",
            )
        )

        if updated == 1:
            return candidate.pk

        return None

    def process_analysis(self, analysis_id):

        analysis = HospitalOperationsAnalysis.objects.get(
            pk=analysis_id
        )

        self.stdout.write(
            f"Processing analysis #{analysis_id}..."
        )

        try:

            from apps.hospital_operations.services.crowd_queue import (
                process_crowd_queue_video
            )

            result = process_crowd_queue_video(analysis)

            analysis.refresh_from_db()

            analysis.result = result
            analysis.status = (
                HospitalOperationsAnalysis.Status.COMPLETED
            )
            analysis.error_message = ""

            analysis.save(
                update_fields=[
                    "result",
                    "status",
                    "error_message",
                    "updated_at",
                ]
            )

            self.stdout.write(
                self.style.SUCCESS(
                    f"Analysis #{analysis_id} completed successfully."
                )
            )

        except Exception as error:

            logger.exception(
                "Video processing failed for analysis #%s",
                analysis_id,
            )

            analysis.status = (
                HospitalOperationsAnalysis.Status.FAILED
            )
            analysis.error_message = str(error)[:5000]

            analysis.save(
                update_fields=[
                    "status",
                    "error_message",
                    "updated_at",
                ]
            )

            self.stderr.write(
                self.style.ERROR(
                    f"Analysis #{analysis_id} failed: {error}"
                )
            )
