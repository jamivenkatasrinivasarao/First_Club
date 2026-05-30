from django.urls import path
from .views import (
    LoginView, RegisterView, LogoutView,
    ProfileView, SubscribePage, ModifyPage, EvaluatePage,
    CatalogView, SubscribeView, ModifySubscriptionView,
    TrackSubscriptionView, EvaluateTierView,
)

urlpatterns = [
    # HTML pages
    path('',            ProfileView.as_view(),  name='profile'),
    path('login/',      LoginView.as_view(),     name='login'),
    path('register/',   RegisterView.as_view(),  name='register'),
    path('logout/',     LogoutView.as_view(),    name='logout'),
    path('subscribe/',  SubscribePage.as_view(), name='subscribe_page'),
    path('modify/',     ModifyPage.as_view(),    name='modify_page'),
    path('evaluate/',   EvaluatePage.as_view(),  name='evaluate_page'),

    # API endpoints
    path('api/catalog/',       CatalogView.as_view(),          name='catalog'),
    path('api/subscribe/',     SubscribeView.as_view(),         name='subscribe'),
    path('api/modify/',        ModifySubscriptionView.as_view(),name='modify'),
    path('api/track/',         TrackSubscriptionView.as_view(), name='track'),
    path('api/evaluate-tier/', EvaluateTierView.as_view(),      name='evaluate-tier'),
]
