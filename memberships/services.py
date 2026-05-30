from django.db import transaction
from django.utils import timezone
from datetime import timedelta
from .models import UserSubscription, MembershipPlan, MembershipTier, TierCriteriaRule

class MembershipService:

    @staticmethod
    def get_available_catalog():
        return {
            "plans": MembershipPlan.objects.all(),
            "tiers": MembershipTier.objects.all().order_by('rank')
        }

    @staticmethod
    @transaction.atomic
    def subscribe_user(user, plan_id, tier_id):
        plan = MembershipPlan.objects.get(id=plan_id)
        tier = MembershipTier.objects.get(id=tier_id)
        start_date = timezone.now()
        expiry_date = start_date + timedelta(days=plan.duration_days)

        subscription, created = UserSubscription.objects.select_for_update().get_or_create(
            user=user,
            defaults={'plan': plan, 'tier': tier, 'start_date': start_date, 'expiry_date': expiry_date, 'is_active': True}
        )

        if not created:
            subscription.plan = plan
            subscription.tier = tier
            subscription.start_date = start_date
            subscription.expiry_date = expiry_date
            subscription.is_active = True
            subscription.save()

        return subscription

    @staticmethod
    @transaction.atomic
    def change_subscription(user, target_tier_id=None, target_plan_id=None, cancel=False):
        subscription = UserSubscription.objects.select_for_update().get(user=user)

        if cancel:
            subscription.is_active = False
            subscription.save()
            return subscription

        if target_tier_id:
            subscription.tier = MembershipTier.objects.get(id=target_tier_id)
        if target_plan_id:
            plan = MembershipPlan.objects.get(id=target_plan_id)
            subscription.plan = plan
            subscription.expiry_date = subscription.start_date + timedelta(days=plan.duration_days)
        
        subscription.save()
        return subscription

    @staticmethod
    @transaction.atomic
    def evaluate_and_update_tier(user, mock_order_count=0, mock_total_spend=0.0, user_cohort=None):
        """
        Dynamically scans all rules across higher tiers and upgrades or downgrades the user.
        Locks the record using select_for_update to avoid concurrency issues during multi-threading.
        """
        try:
            subscription = UserSubscription.objects.select_for_update().get(user=user, is_active=True)
        except UserSubscription.DoesNotExist:
            return None

        matching_tier = MembershipTier.objects.order_by('rank').first() # Fallback base tier
        all_tiers = MembershipTier.objects.all().order_by('-rank') # Process from highest status down

        for tier in all_tiers:
            rules = tier.rules.all()
            if not rules.exists():
                continue
            
            rule_matches = True
            for rule in rules:
                if rule.criteria_type == TierCriteriaRule.CriteriaType.ORDER_COUNT:
                    if mock_order_count < int(rule.value_threshold):
                        rule_matches = False
                elif rule.criteria_type == TierCriteriaRule.CriteriaType.TOTAL_SPEND:
                    if mock_total_spend < float(rule.value_threshold):
                        rule_matches = False
                elif rule.criteria_type == TierCriteriaRule.CriteriaType.USER_COHORT:
                    if user_cohort != rule.value_threshold:
                        rule_matches = False
            
            if rule_matches:
                matching_tier = tier
                break

        if subscription.tier != matching_tier:
            subscription.tier = matching_tier
            subscription.save()

        return subscription