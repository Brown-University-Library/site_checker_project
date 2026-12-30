# -*- coding: utf-8 -*-

import datetime
import logging

from django.db import models
from django.utils import timezone  # Import timezone

from . import settings_app

log = logging.getLogger(__name__)


class CheckSite(models.Model):
    FREQUENCY_UNIT_CHOICES = (
        ('minute', 'Minute'),
        ('hour', 'Hour'),
        ('day', 'Day'),
        ('month', 'Month'),
    )
    name = models.CharField(max_length=50, help_text="""(i.e. 'Josiah home-page' or 'patron_api')""", null=True, blank=True)
    active = models.BooleanField(default=False, help_text='Enable scheduled checks and public status display.')
    url = models.URLField(max_length=200, null=True, blank=True)
    response_expected = models.PositiveIntegerField(
        editable=False, help_text="""for if you want to test the response code, like '200' ('OK')""", null=True, blank=True
    )  # for if you want to test the response code, like '200' ('OK')
    text_expected = models.TextField(help_text='(Text expected somewhere in the response html)', null=True, blank=True)
    check_frequency_number = models.PositiveIntegerField(
        help_text='(More-frequent checks increase server load)', null=True, blank=True
    )
    check_frequency_unit = models.CharField(
        max_length=10, choices=FREQUENCY_UNIT_CHOICES, default='hour', null=True, blank=True
    )
    calculated_seconds = models.PositiveIntegerField(
        help_text='(Seconds until next check; set automatically on save, and when script runs)',
        editable=False,
        null=True,
        blank=True,
    )  # stores calculated frequence in seconds
    email_addresses = models.TextField(
        help_text='(Separate multiple email-addresses with a comma, like aaa@example.com, bbb@example.com)',
        null=True,
        blank=True,
    )
    email_message = models.TextField(help_text='(Will be included in body of email)', null=True, blank=True)
    recent_checked_time = models.DateTimeField(help_text='(Set automatically when script runs)', null=True, blank=True)
    recent_checked_result = models.CharField(
        max_length=50, help_text='(Set automatically when script runs)', null=True, blank=True
    )
    previous_checked_result = models.CharField(
        max_length=50, editable=False, help_text='(Set automatically when script runs)', null=True, blank=True
    )
    pre_previous_checked_result = models.CharField(
        max_length=50, editable=False, help_text='(Set automatically when script runs)', null=True, blank=True
    )
    next_check_time = models.DateTimeField(
        help_text='(Set automatically when script runs)', null=True, blank=True
    )  # stores calculated recent_checked_time + calculated_seconds

    def __unicode__(self):
        return self.name

    def save(self):
        ## fill in recent_checked_time with current date if necessary
        if self.recent_checked_time is None:
            self.recent_checked_time = timezone.make_aware(datetime.datetime(2000, 1, 15))
        ## update calculated_seconds
        self.calculated_seconds = self.createDeltaSeconds(self.check_frequency_number, self.check_frequency_unit)
        ## update next_check_time
        self.next_check_time = self.createDeltaTime(self.recent_checked_time, self.calculated_seconds)
        ## handle empty results on initial save
        if self.recent_checked_result is None:
            self.recent_checked_result = 'init'
        if self.previous_checked_result is None:
            self.previous_checked_result = 'init'
        if self.pre_previous_checked_result is None:
            self.pre_previous_checked_result = 'init'
        ## call the real save method
        super(CheckSite, self).save()

    def createDeltaSeconds(self, frequency_integer, unit_string):
        minute_value = 60
        hour_value = minute_value * 60
        day_value = hour_value * 24
        # month_value = 365 / 12
        month_value = day_value * (365 / 12)  # converts average month duration to seconds
        unit_dict = {'minute': minute_value, 'hour': hour_value, 'day': day_value, 'month': month_value}
        return unit_dict[unit_string] * frequency_integer

    def createDeltaTime(self, start_time, delta_seconds):
        normal_time_delta = datetime.timedelta(seconds=delta_seconds)
        if self.recent_checked_result == 'passed':
            time_delta = normal_time_delta
        else:  # on failure check at least every five minutes
            default_error_recheck_delta = datetime.timedelta(minutes=settings_app.DEFAULT_RECHECK_MINUTES)
            if normal_time_delta < default_error_recheck_delta:
                time_delta = normal_time_delta
            else:
                time_delta = default_error_recheck_delta
        return start_time + time_delta

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'CheckSite Entries'

    ## end class CheckSite()
