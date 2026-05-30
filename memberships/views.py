# import json
# from django.views import View
# from django.http import JsonResponse
# from django.shortcuts import render, redirect
# from django.contrib.auth import login, logout, authenticate
# from django.contrib.auth.models import User
# from django.contrib import messages
# from django.utils.decorators import method_decorator
# from django.views.decorators.csrf import csrf_exempt
# from django.contrib.auth.decorators import login_required
# from django.utils import timezone
# from decimal import Decimal

# from .models import UserSubscription, MembershipPlan, MembershipTier
# from .services import MembershipService


# # ─────────────────────────────────────────
# # HELPERS  (replaces serializers)
# # ─────────────────────────────────────────

# def plan_to_dict(plan):
#     return {
#         'id': plan.id,
#         'name': plan.name,
#         'display': plan.get_name_display(),
#         'price': str(plan.price),
#         'duration_days': plan.duration_days,
#     }

# def tier_to_dict(tier):
#     rules = [{'criteria_type': r.criteria_type, 'value_threshold': r.value_threshold}
#              for r in tier.rules.all()]
#     return {
#         'id': tier.id,
#         'name': tier.name,
#         'rank': tier.rank,
#         'free_delivery': tier.free_delivery,
#         'discount_percentage': str(tier.discount_percentage),
#         'early_access': tier.early_access,
#         'priority_support': tier.priority_support,
#         'configurable_perks': tier.configurable_perks,
#         'rules': rules,
#     }

# def subscription_to_dict(sub):
#     days_left = 0
#     if sub.is_active and not sub.is_expired:
#         days_left = (sub.expiry_date - timezone.now()).days
#     return {
#         'id': sub.id,
#         'user': sub.user.username,
#         'plan': plan_to_dict(sub.plan),
#         'tier': tier_to_dict(sub.tier),
#         'start_date': sub.start_date.strftime('%d %b %Y'),
#         'expiry_date': sub.expiry_date.strftime('%d %b %Y'),
#         'is_active': sub.is_active,
#         'is_expired': sub.is_expired,
#         'days_left': days_left,
#     }


# # ─────────────────────────────────────────
# # AUTH VIEWS (HTML)
# # ─────────────────────────────────────────

# class LoginView(View):
#     def get(self, request):
#         if request.user.is_authenticated:
#             return redirect('profile')
#         return render(request, 'memberships/login.html')

#     def post(self, request):
#         username = request.POST.get('username', '').strip()
#         password = request.POST.get('password', '')
#         user = authenticate(request, username=username, password=password)
#         if user:
#             login(request, user)
#             return redirect('profile')
#         messages.error(request, 'Invalid username or password.')
#         return render(request, 'memberships/login.html')


# class RegisterView(View):
#     def get(self, request):
#         if request.user.is_authenticated:
#             return redirect('profile')
#         return render(request, 'memberships/login.html')

#     def post(self, request):
#         username = request.POST.get('username', '').strip()
#         password = request.POST.get('password', '')
#         email    = request.POST.get('email', '').strip()
#         if User.objects.filter(username=username).exists():
#             messages.error(request, 'Username already taken.')
#             return render(request, 'memberships/login.html')
#         user = User.objects.create_user(username=username, password=password, email=email)
#         login(request, user)
#         return redirect('profile')


# class LogoutView(View):
#     def get(self, request):
#         logout(request)
#         return redirect('login')


# # ─────────────────────────────────────────
# # HTML PAGE VIEWS
# # ─────────────────────────────────────────

# @method_decorator(login_required, name='dispatch')
# class ProfileView(View):
#     """Profile page — membership details + payment diff calculator"""
#     def get(self, request):
#         subscription = None
#         try:
#             subscription = UserSubscription.objects.get(user=request.user)
#         except UserSubscription.DoesNotExist:
#             pass

#         days_left = 0
#         if subscription and subscription.is_active and not subscription.is_expired:
#             days_left = max((subscription.expiry_date - timezone.now()).days, 0)

#         plans = MembershipPlan.objects.all()
#         tiers = MembershipTier.objects.all().order_by('rank')
#         return render(request, 'memberships/profile.html', {
#             'subscription': subscription,
#             'plans': plans,
#             'tiers': tiers,
#             'days_left': days_left,
#         })


# @method_decorator(login_required, name='dispatch')
# class SubscribePage(View):
#     def get(self, request):
#         catalog = MembershipService.get_available_catalog()
#         return render(request, 'memberships/subscribe.html', {
#             'plans': catalog['plans'],
#             'tiers': catalog['tiers'],
#         })


# @method_decorator(login_required, name='dispatch')
# class ModifyPage(View):
#     def get(self, request):
#         subscription = None
#         try:
#             subscription = UserSubscription.objects.get(user=request.user)
#         except UserSubscription.DoesNotExist:
#             pass
#         catalog = MembershipService.get_available_catalog()
#         return render(request, 'memberships/modify.html', {
#             'subscription': subscription,
#             'plans': catalog['plans'],
#             'tiers': catalog['tiers'],
#         })


# @method_decorator(login_required, name='dispatch')
# class EvaluatePage(View):
#     def get(self, request):
#         subscription = None
#         try:
#             subscription = UserSubscription.objects.get(user=request.user)
#         except UserSubscription.DoesNotExist:
#             pass
#         tiers = MembershipTier.objects.all().order_by('rank')
#         return render(request, 'memberships/evaluate.html', {
#             'subscription': subscription,
#             'tiers': tiers,
#         })


# # ─────────────────────────────────────────
# # API VIEWS  (same class structure as original, no DRF)
# # ─────────────────────────────────────────

# class CatalogView(View):
#     """GET /api/catalog/"""
#     def get(self, request):
#         catalog = MembershipService.get_available_catalog()
#         return JsonResponse({
#             'plans': [plan_to_dict(p) for p in catalog['plans']],
#             'tiers': [tier_to_dict(t) for t in catalog['tiers']],
#         })


# @method_decorator(login_required, name='dispatch')
# class SubscribeView(View):
#     """POST /api/subscribe/"""
#     def post(self, request):
#         try:
#             body = json.loads(request.body)
#         except json.JSONDecodeError:
#             return JsonResponse({'error': 'Invalid JSON'}, status=400)

#         plan_id = body.get('plan_id')
#         tier_id = body.get('tier_id')
#         if not plan_id or not tier_id:
#             return JsonResponse({'error': 'plan_id and tier_id are mandatory parameters'}, status=400)

#         already_exists = UserSubscription.objects.filter(user=request.user).exists()
#         subscription = MembershipService.subscribe_user(request.user, plan_id, tier_id)
#         status_code = 200 if already_exists else 201
#         return JsonResponse(subscription_to_dict(subscription), status=status_code)


# @method_decorator(login_required, name='dispatch')
# class ModifySubscriptionView(View):
#     """PATCH /api/modify/"""
#     def patch(self, request):
#         try:
#             body = json.loads(request.body)
#         except json.JSONDecodeError:
#             return JsonResponse({'error': 'Invalid JSON'}, status=400)

#         action         = body.get('action')
#         target_tier_id = body.get('tier_id')
#         target_plan_id = body.get('plan_id')

#         try:
#             if action == 'cancel':
#                 sub = MembershipService.change_subscription(request.user, cancel=True)
#             else:
#                 sub = MembershipService.change_subscription(
#                     user=request.user,
#                     target_tier_id=target_tier_id,
#                     target_plan_id=target_plan_id,
#                 )
#             return JsonResponse(subscription_to_dict(sub))
#         except UserSubscription.DoesNotExist:
#             return JsonResponse({'error': 'No subscription found'}, status=404)


# @method_decorator(login_required, name='dispatch')
# class TrackSubscriptionView(View):
#     """GET /api/track/"""
#     def get(self, request):
#         try:
#             sub = UserSubscription.objects.get(user=request.user)
#             return JsonResponse(subscription_to_dict(sub))
#         except UserSubscription.DoesNotExist:
#             return JsonResponse({'error': 'No active membership record discovered for this account'}, status=404)


# @method_decorator(login_required, name='dispatch')
# class EvaluateTierView(View):
#     """POST /api/evaluate-tier/"""
#     def post(self, request):
#         try:
#             body = json.loads(request.body)
#         except json.JSONDecodeError:
#             return JsonResponse({'error': 'Invalid JSON'}, status=400)

#         order_count = body.get('order_count', 0)
#         total_spend = body.get('total_spend', 0.0)
#         cohort      = body.get('cohort', None)

#         sub = MembershipService.evaluate_and_update_tier(
#             user=request.user,
#             mock_order_count=order_count,
#             mock_total_spend=total_spend,
#             user_cohort=cohort,
#         )
#         if not sub:
#             return JsonResponse({'error': 'No subscription to update tier on'}, status=400)
#         return JsonResponse(subscription_to_dict(sub))
import json
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework import status

from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.models import User
from django.contrib import messages
from django.utils.decorators import method_decorator
from django.contrib.auth.decorators import login_required
from django.utils import timezone

from .models import UserSubscription, MembershipPlan, MembershipTier
from .services import MembershipService


# ─────────────────────────────────────────
# HELPERS  (replaces serializers)
# ─────────────────────────────────────────

def plan_to_dict(plan):
    return {
        'id': plan.id,
        'name': plan.name,
        'display': plan.get_name_display(),
        'price': str(plan.price),
        'duration_days': plan.duration_days,
    }

def tier_to_dict(tier):
    rules = [{'criteria_type': r.criteria_type, 'value_threshold': r.value_threshold}
             for r in tier.rules.all()]
    return {
        'id': tier.id,
        'name': tier.name,
        'rank': tier.rank,
        'free_delivery': tier.free_delivery,
        'discount_percentage': str(tier.discount_percentage),
        'early_access': tier.early_access,
        'priority_support': tier.priority_support,
        'configurable_perks': tier.configurable_perks,
        'rules': rules,
    }

def subscription_to_dict(sub):
    days_left = 0
    if sub.is_active and not sub.is_expired:
        days_left = (sub.expiry_date - timezone.now()).days
    return {
        'id': sub.id,
        'user': sub.user.username,
        'plan': plan_to_dict(sub.plan),
        'tier': tier_to_dict(sub.tier),
        'start_date': sub.start_date.strftime('%d %b %Y'),
        'expiry_date': sub.expiry_date.strftime('%d %b %Y'),
        'is_active': sub.is_active,
        'is_expired': sub.is_expired,
        'days_left': days_left,
    }


# ─────────────────────────────────────────
# AUTH VIEWS (HTML — unchanged, uses Django)
# ─────────────────────────────────────────

class LoginView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        if request.user.is_authenticated:
            return redirect('profile')
        return render(request._request, 'memberships/login.html')

    def post(self, request):
        username = request._request.POST.get('username', '').strip()
        password = request._request.POST.get('password', '')
        user = authenticate(request._request, username=username, password=password)
        if user:
            login(request._request, user)
            return redirect('profile')
        messages.error(request._request, 'Invalid username or password.')
        return render(request._request, 'memberships/login.html')


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        if request.user.is_authenticated:
            return redirect('profile')
        return render(request._request, 'memberships/login.html')

    def post(self, request):
        username = request._request.POST.get('username', '').strip()
        password = request._request.POST.get('password', '')
        email    = request._request.POST.get('email', '').strip()
        if User.objects.filter(username=username).exists():
            messages.error(request._request, 'Username already taken.')
            return render(request._request, 'memberships/login.html')
        user = User.objects.create_user(username=username, password=password, email=email)
        login(request._request, user)
        return redirect('profile')


class LogoutView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        logout(request._request)
        return redirect('login')


# ─────────────────────────────────────────
# HTML PAGE VIEWS
# ─────────────────────────────────────────

class ProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        subscription = None
        try:
            subscription = UserSubscription.objects.get(user=request.user)
        except UserSubscription.DoesNotExist:
            pass

        days_left = 0
        if subscription and subscription.is_active and not subscription.is_expired:
            days_left = max((subscription.expiry_date - timezone.now()).days, 0)

        plans = MembershipPlan.objects.all()
        tiers = MembershipTier.objects.all().order_by('rank')
        return render(request._request, 'memberships/profile.html', {
            'subscription': subscription,
            'plans': plans,
            'tiers': tiers,
            'days_left': days_left,
        })


class SubscribePage(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        catalog = MembershipService.get_available_catalog()
        return render(request._request, 'memberships/subscribe.html', {
            'plans': catalog['plans'],
            'tiers': catalog['tiers'],
        })


class ModifyPage(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        subscription = None
        try:
            subscription = UserSubscription.objects.get(user=request.user)
        except UserSubscription.DoesNotExist:
            pass
        catalog = MembershipService.get_available_catalog()
        return render(request._request, 'memberships/modify.html', {
            'subscription': subscription,
            'plans': catalog['plans'],
            'tiers': catalog['tiers'],
        })


class EvaluatePage(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        subscription = None
        try:
            subscription = UserSubscription.objects.get(user=request.user)
        except UserSubscription.DoesNotExist:
            pass
        tiers = MembershipTier.objects.all().order_by('rank')
        return render(request._request, 'memberships/evaluate.html', {
            'subscription': subscription,
            'tiers': tiers,
        })


# ─────────────────────────────────────────
# API VIEWS  — APIView, Response, no serializers
# ─────────────────────────────────────────

class CatalogView(APIView):
    """GET /api/catalog/"""
    permission_classes = [AllowAny]

    def get(self, request):
        catalog = MembershipService.get_available_catalog()
        return Response({
            'plans': [plan_to_dict(p) for p in catalog['plans']],
            'tiers': [tier_to_dict(t) for t in catalog['tiers']],
        }, status=status.HTTP_200_OK)


class SubscribeView(APIView):
    """POST /api/subscribe/"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        plan_id = request.data.get('plan_id')
        tier_id = request.data.get('tier_id')

        if not plan_id or not tier_id:
            return Response(
                {'error': 'plan_id and tier_id are mandatory parameters'},
                status=status.HTTP_400_BAD_REQUEST
            )

        already_exists = UserSubscription.objects.filter(user=request.user).exists()
        subscription   = MembershipService.subscribe_user(request.user, plan_id, tier_id)
        http_status    = status.HTTP_200_OK if already_exists else status.HTTP_201_CREATED
        return Response(subscription_to_dict(subscription), status=http_status)


class ModifySubscriptionView(APIView):
    """PATCH /api/modify/"""
    permission_classes = [IsAuthenticated]

    def patch(self, request):
        action         = request.data.get('action')
        target_tier_id = request.data.get('tier_id')
        target_plan_id = request.data.get('plan_id')

        try:
            if action == 'cancel':
                sub = MembershipService.change_subscription(request.user, cancel=True)
            else:
                sub = MembershipService.change_subscription(
                    user=request.user,
                    target_tier_id=target_tier_id,
                    target_plan_id=target_plan_id,
                )
            return Response(subscription_to_dict(sub), status=status.HTTP_200_OK)
        except UserSubscription.DoesNotExist:
            return Response(
                {'error': 'No subscription found'},
                status=status.HTTP_404_NOT_FOUND
            )


class TrackSubscriptionView(APIView):
    """GET /api/track/"""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            sub = UserSubscription.objects.get(user=request.user)
            return Response(subscription_to_dict(sub), status=status.HTTP_200_OK)
        except UserSubscription.DoesNotExist:
            return Response(
                {'error': 'No active membership record discovered for this account'},
                status=status.HTTP_404_NOT_FOUND
            )


class EvaluateTierView(APIView):
    """POST /api/evaluate-tier/"""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        order_count = request.data.get('order_count', 0)
        total_spend = request.data.get('total_spend', 0.0)
        cohort      = request.data.get('cohort', None)

        sub = MembershipService.evaluate_and_update_tier(
            user=request.user,
            mock_order_count=order_count,
            mock_total_spend=total_spend,
            user_cohort=cohort,
        )
        if not sub:
            return Response(
                {'error': 'No subscription to update tier on'},
                status=status.HTTP_400_BAD_REQUEST
            )
        return Response(subscription_to_dict(sub), status=status.HTTP_200_OK)