from django.urls import path
from . import views

app_name = 'moderation'

urlpatterns = [
    path('', views.ModerationQueueView.as_view(), name='queue'),
    path('bulk-upload/', views.BulkUploadView.as_view(), name='bulk_upload'),
    path('export/', views.ExportView.as_view(), name='export'),
]
