import importlib.util
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch

for _mod in (
    "playwright",
    "playwright.sync_api",
    "bs4",
    "requests",
    "dotenv",
    "openai",
    "google",
    "google.genai",
):
    _top = _mod.split(".")[0]
    if _top in sys.modules or importlib.util.find_spec(_top) is None:
        sys.modules.setdefault(_mod, MagicMock())

from core.database import Database
from core.models import AcademicActivity, ActivityType, Course, SubmissionStatus
from engine.monitor import AcademicMonitorAgent


class DailySummaryLateSubmittedTests(unittest.TestCase):
    def test_late_submitted_is_classified_as_completed_not_upcoming_or_pending(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            db = Database(db_path=str(Path(tmpdir) / "test.db"))
            db.set_setting("daily_summary_enabled", "true")
            db.set_setting("daily_summary_time", "08:00")
            db.set_setting("last_daily_summary_date", "")
            db.upsert_course(Course(course_id="c1", name="Synthetic Course"))

            now_dt = datetime.now().replace(hour=9, minute=0, second=0, microsecond=0)
            soon_deadline = datetime.now() + timedelta(hours=24)

            late_item = AcademicActivity(
                activity_id="act-late",
                course_id="c1",
                course_name="Synthetic Course",
                activity_type=ActivityType.ASSIGNMENT,
                title="Late Assignment",
                deadline=soon_deadline,
                submission_status=SubmissionStatus.LATE_SUBMITTED,
            )
            pending_item = AcademicActivity(
                activity_id="act-pending",
                course_id="c1",
                course_name="Synthetic Course",
                activity_type=ActivityType.ASSIGNMENT,
                title="Pending Assignment",
                deadline=soon_deadline,
                submission_status=SubmissionStatus.NOT_SUBMITTED,
            )
            submitted_item = AcademicActivity(
                activity_id="act-submitted",
                course_id="c1",
                course_name="Synthetic Course",
                activity_type=ActivityType.PROJECT,
                title="On-Time Project",
                deadline=soon_deadline,
                submission_status=SubmissionStatus.SUBMITTED,
            )
            graded_item = AcademicActivity(
                activity_id="act-graded",
                course_id="c1",
                course_name="Synthetic Course",
                activity_type=ActivityType.ASSIGNMENT,
                title="Graded Assignment",
                deadline=soon_deadline,
                submission_status=SubmissionStatus.GRADED,
            )

            for item in (late_item, pending_item, submitted_item, graded_item):
                db.upsert_activity(item)

            notifier = MagicMock()
            notifier.send_message.return_value = (True, "ok")

            agent = AcademicMonitorAgent(
                auth=MagicMock(),
                db=db,
                extractor=MagicMock(),
                notifier=notifier,
                whatsapp_to_number="+10000000000",
            )

            captured = {}

            def _capture_summary(**kwargs):
                captured.update(kwargs)
                return "daily summary body"

            with patch("engine.monitor.datetime") as mock_dt, patch(
                "engine.monitor.NotificationFormatter.format_daily_summary",
                side_effect=_capture_summary,
            ):
                mock_dt.now.return_value = now_dt
                agent._check_daily_summary([])

            notifier.send_message.assert_called_once()
            upcoming_ids = {a.activity_id for a in captured["upcoming_items"]}
            unsubmitted_ids = {a.activity_id for a in captured["unsubmitted_items"]}
            submitted_ids = {a.activity_id for a in captured["submitted_items"]}

            self.assertEqual(upcoming_ids, {"act-pending"})
            self.assertEqual(unsubmitted_ids, {"act-pending"})
            self.assertEqual(submitted_ids, {"act-late", "act-submitted", "act-graded"})


if __name__ == "__main__":
    unittest.main()
