from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta

class PlanDuration(models.TextChoices):
    MONTHLY = 'MONTHLY', 'Monthly'
    QUARTERLY = 'QUARTERLY', 'Quarterly'
    YEARLY = 'YEARLY', 'Yearly'

class MembershipPlan(models.Model):
    name = models.CharField(max_length=50, choices=PlanDuration.choices, unique=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    duration_days = models.IntegerField()

class MembershipTier(models.Model):
    name = models.CharField(max_length=50, unique=True) # e.g., Regular, Silver, Gold, Platinum
    rank = models.IntegerField(unique=True, help_text="Higher rank means higher tier status")
    free_delivery = models.BooleanField(default=False)
    discount_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=0.00)
    early_access = models.BooleanField(default=False)
    priority_support = models.BooleanField(default=False)
    configurable_perks = models.JSONField(default=dict, blank=True, help_text="Additional JSON perks")

class TierCriteriaRule(models.Model):
    class CriteriaType(models.TextChoices):
        ORDER_COUNT = 'ORDER_COUNT', 'Min Order Count'
        TOTAL_SPEND = 'TOTAL_SPEND', 'Min Total Spend in a Month'
        USER_COHORT = 'USER_COHORT', 'Specific User Cohort Matches'

    tier = models.ForeignKey(MembershipTier, on_delete=models.CASCADE, related_name='rules')
    criteria_type = models.CharField(max_length=50, choices=CriteriaType.choices)
    value_threshold = models.CharField(max_length=255, help_text="Threshold value or cohort string identifier")

class UserSubscription(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='subscription')
    plan = models.ForeignKey(MembershipPlan, on_delete=models.PROTECT)
    tier = models.ForeignKey(MembershipTier, on_delete=models.PROTECT)
    start_date = models.DateTimeField(default=timezone.now)
    expiry_date = models.DateTimeField()
    is_active = models.BooleanField(default=True)

    def save(self, *args, **kwargs):
        if not self.expiry_date and self.plan:
            self.expiry_date = self.start_date + timedelta(days=self.plan.duration_days)
        super().save(*args, **kwargs)

    @property
    def is_expired(self):
        return timezone.now() > self.expiry_date