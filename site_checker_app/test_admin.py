from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse


class CheckSiteAdminTests(TestCase):
    def test_add_check(self) -> None:
        """
        Checks that the admin form requires expected text and a saved check appears on the status page.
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

        status = self.client.get(reverse('show_status_url'))
        self.assertContains(status, 'Example service')
        self.assertContains(status, '1 service-entries listed')
        self.assertContains(status, '2 hours')
        self.assertContains(status, '<span class="init">init</span>')
