from django.urls import path
from . import views

app_name = 'common'

urlpatterns = [
    path('api/items/', views.ItemAPIView.as_view(), name='api_items'),
    path('api/items/<int:item_id>/matches/', views.MatchAPIView.as_view(), name='api_matches'),
    path('api/items/<int:item_id>/duplicates/', views.DuplicateAPIView.as_view(), name='api_duplicates'),
    path('api/claims/', views.ClaimAPIView.as_view(), name='api_claims'),
    path('api/claims/<int:claim_id>/decision/', views.ClaimDecisionAPIView.as_view(), name='api_claim_decision'),
    path('api/claims/<int:claim_id>/messages/', views.MessageAPIView.as_view(), name='api_messages'),
    path('api/notifications/read/', views.NotificationReadAPIView.as_view(), name='api_notifications_read'),
    path('api/reports/', views.ReportAPIView.as_view(), name='api_reports'),
    path('api/categories/', views.CategoryAPIView.as_view(), name='api_categories'),
    path('api/tags/', views.TagAPIView.as_view(), name='api_tags'),
]
