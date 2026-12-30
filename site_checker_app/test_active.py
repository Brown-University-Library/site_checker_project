from unittest.mock import patch

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from django.utils import timezone

from site_checker_app.lib import utility_code
from site_checker_app.models import CheckSite


class ActiveCheckTests(TestCase):
    def test_only_active_checks_are_run(self) -> None:
        """Checks that only an active, due service is passed to the check and email logic."""
        active = CheckSite(
            name='Enabled', active=True, check_frequency_number=1, check_frequency_unit='minute'
        )
        inactive = CheckSite(
            name='Draft', check_frequency_number=1, check_frequency_unit='minute'
        )
        active.save()
        inactive.save()
        self.assertFalse(inactive.active)

        with (
            patch.object(utility_code, 'checkSiteV2') as check,
            patch.object(utility_code, 'runEmailCheck', return_value='no_email') as email,
        ):
            due = utility_code.grabSitesToCheck(timezone.now())['query_set']
            self.assertEqual(utility_code.checkSites(due), 'done')
            check.assert_called_once_with(active)
            email.assert_called_once_with(active)


class ActiveCheckMigrationTests(TransactionTestCase):
    def test_existing_checks_stay_active(self) -> None:
        """Checks that upgrading preserves existing service state and defaults new checks to inactive."""
        before = [('site_checker_app', '0002_align_checksite_fields_django52')]
        after = [('site_checker_app', '0003_checksite_active')]
        executor = MigrationExecutor(connection)
        try:
            executor.migrate(before)
            old = executor.loader.project_state(before).apps.get_model('site_checker_app', 'CheckSite')
            saved = old.objects.create(name='Existing service', recent_checked_result='passed')
            executor = MigrationExecutor(connection)
            executor.migrate(after)
            new = executor.loader.project_state(after).apps.get_model('site_checker_app', 'CheckSite')
            migrated = new.objects.get(pk=saved.pk)
            self.assertTrue(migrated.active)
            self.assertEqual(migrated.name, 'Existing service')
            self.assertEqual(migrated.recent_checked_result, 'passed')
            self.assertFalse(new.objects.create(name='New service').active)
        finally:
            executor = MigrationExecutor(connection)
            executor.migrate(after)
