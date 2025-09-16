from django.urls import path
from . import views

app_name = 'claims'

urlpatterns = [
    path('<int:claim_id>/', views.ClaimDetailView.as_view(), name='claim_detail'),
    path('create/<int:item_id>/', views.ClaimCreateView.as_view(), name='claim_create'),
    path('<int:claim_id>/decision/', views.ClaimDecisionView.as_view(), name='claim_decision'),
    path('<int:claim_id>/add-proof/', views.AddProofView.as_view(), name='add_proof'),
]
