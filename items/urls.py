from django.urls import path
from . import views

app_name = 'items'

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    path('items/', views.ItemListView.as_view(), name='item_list'),
    path('items/create/', views.ItemCreateView.as_view(), name='item_create'),
    path('items/<int:pk>-<slug:slug>/', views.ItemDetailView.as_view(), name='item_detail'),
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),
]
