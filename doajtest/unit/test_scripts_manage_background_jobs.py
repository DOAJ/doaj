""" Test the background job management script """
from unittest.mock import patch, MagicMock

from doajtest.helpers import DoajTestCase
from portality import models
from portality.constants import BgjobOutcomeStatus, BGJOB_STATUS_QUEUED
from portality.scripts import manage_background_jobs


class TestManageBackgroundJobs(DoajTestCase):

    def test_01_requeue_resets_outcome_status(self):
        job = models.BackgroundJob()
        job.action = "article_bulk_delete"
        job.fail()
        job.outcome_fail()

        handler = MagicMock()
        with patch.object(manage_background_jobs, "get_action_handler", return_value=handler):
            manage_background_jobs.handle_requeue(job)

        assert job.status == BGJOB_STATUS_QUEUED
        assert job.outcome_status == BgjobOutcomeStatus.Pending
        handler.submit.assert_called_once_with(job)
