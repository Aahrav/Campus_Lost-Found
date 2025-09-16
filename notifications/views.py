from django.shortcuts import render
from django.views.generic import ListView, View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from .models import Notification


class NotificationListView(LoginRequiredMixin, ListView):
    model = Notification
    template_name = 'notifications/list.html'
    context_object_name = 'notifications'
    
    def get_queryset(self):
        return self.request.user.notifications.all()


class MarkReadView(LoginRequiredMixin, View):
    def post(self, request):
        return JsonResponse({'status': 'success'})
