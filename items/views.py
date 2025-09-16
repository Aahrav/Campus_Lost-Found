from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, CreateView, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.core.exceptions import ValidationError
from .models import Item, Category, Tag
from .forms import ItemForm
from common.security import SecurityValidator, ContentModerator, rate_limit


class HomeView(TemplateView):
    template_name = 'items/home.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['recent_lost'] = Item.objects.filter(type='LOST', status='OPEN')[:6]
        context['recent_found'] = Item.objects.filter(type='FOUND', status='OPEN')[:6]
        context['categories'] = Category.objects.all()
        return context


class ItemListView(ListView):
    model = Item
    template_name = 'items/item_list.html'
    context_object_name = 'items'
    paginate_by = 12
    
    def get_queryset(self):
        queryset = Item.objects.filter(status='OPEN')
        
        # Filter by type
        item_type = self.request.GET.get('type')
        if item_type in ['LOST', 'FOUND']:
            queryset = queryset.filter(type=item_type)
        
        # Filter by category
        category = self.request.GET.get('category')
        if category:
            queryset = queryset.filter(category__slug=category)
        
        # Search query
        q = self.request.GET.get('q')
        if q:
            queryset = queryset.filter(title__icontains=q)
        
        return queryset.order_by('-created_at')


class ItemDetailView(DetailView):
    model = Item
    template_name = 'items/item_detail.html'
    context_object_name = 'item'


class ItemCreateView(LoginRequiredMixin, CreateView):
    model = Item
    template_name = 'items/item_create.html'
    fields = ['type', 'title', 'description', 'category', 'serial_number', 'unique_marks']
    
    def get_success_url(self):
        return self.object.get_absolute_url()
    
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)
    
    def form_valid(self, form):
        try:
            # Validate content security
            SecurityValidator.validate_text_content(form.cleaned_data['title'], 'title')
            SecurityValidator.validate_text_content(form.cleaned_data['description'], 'description')
            
            form.instance.owner = self.request.user
            response = super().form_valid(form)
            
            # Auto-moderate content
            flags = ContentModerator.auto_moderate_item(self.object)
            if flags:
                messages.warning(self.request, f'Content flagged for review: {", ".join(flags)}')
            
            return response
            
        except ValidationError as e:
            for error in e.messages:
                messages.error(self.request, error)
            return self.form_invalid(form)


class DashboardView(LoginRequiredMixin, TemplateView):
    template_name = 'items/dashboard.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context['my_items'] = user.items.all()[:10]
        context['my_claims'] = user.claims.all()[:10]
        context['notifications'] = user.notifications.filter(is_read=False)[:5]
        return context
