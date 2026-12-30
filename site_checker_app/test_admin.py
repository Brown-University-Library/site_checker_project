from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from site_checker_app.lib import utility_code
from site_checker_app.models import CheckSite


class CheckSiteAdminTests(TestCase):
    def test_add_check(self) -> None:
        """
        Checks that saved checks are private and unscheduled until activated in the admin.
        """
        self.client.force_login(User.objects.create_superuser(username='test-admin'))
        add_url = reverse('admin:site_checker_app_checksite_add')
        form = {
            'name': 'Example service',
            'url': 'https://example.com/',
            'check_frequency_number': '2',
            'check_frequency_unit': 'hour',
            'email_addresses': 'tester@example.com',
        }

        response = self.client.post(add_url, form)
        self.assertContains(response, 'This field is required.')

        form['text_expected'] = 'Available'
        response = self.client.post(add_url, form, follow=True)
        self.assertRedirects(response, reverse('admin:site_checker_app_checksite_changelist'))
        self.assertContains(response, 'Example service')

        site = CheckSite.objects.get(name='Example service')
        self.assertFalse(site.active)
        status = self.client.get(reverse('show_status_url'))
        self.assertNotContains(status, 'Example service')
        self.assertFalse(utility_code.grabSitesToCheck(timezone.now())['query_set'].exists())

        change_url = reverse('admin:site_checker_app_checksite_change', args=[site.pk])
        form['active'] = 'on'
        response = self.client.post(change_url, form, follow=True)
        self.assertRedirects(response, reverse('admin:site_checker_app_checksite_changelist'))
        site.refresh_from_db()
        self.assertTrue(site.active)
        self.assertEqual(list(utility_code.grabSitesToCheck(timezone.now())['query_set']), [site])
        status = self.client.get(reverse('show_status_url'))
        self.assertContains(status, 'Example service')
        self.assertContains(status, '1 service-entries listed')
        self.assertContains(status, '2 hours')
        self.assertContains(status, '<span class="init">init</span>')

        del form['active']
        response = self.client.post(change_url, form, follow=True)
        self.assertRedirects(response, reverse('admin:site_checker_app_checksite_changelist'))
        site.refresh_from_db()
        self.assertFalse(site.active)
        self.assertFalse(utility_code.grabSitesToCheck(timezone.now())['query_set'].exists())
        self.assertNotContains(self.client.get(reverse('show_status_url')), 'Example service')
