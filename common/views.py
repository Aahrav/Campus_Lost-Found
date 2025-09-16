from django.shortcuts import render, get_object_or_404
from django.views.generic import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.db.models import Q
import json

from items.models import Item, Category, Tag
from claims.models import Claim
from notifications.models import Notification, Report
from .matching import matcher
from .duplicate_detection import duplicate_detector


class ItemAPIView(LoginRequiredMixin, View):
    def get(self, request):
        # Get query parameters
        search = request.GET.get('search', '')
        category_id = request.GET.get('category')
        item_type = request.GET.get('type')
        status = request.GET.get('status', 'ACTIVE')
        page = int(request.GET.get('page', 1))
        per_page = int(request.GET.get('per_page', 10))
        
        # Base queryset
        items = Item.objects.select_related('owner', 'category').prefetch_related('tags')
        
        # Apply filters
        if status:
            items = items.filter(status=status)
        
        if search:
            items = items.filter(
                Q(title__icontains=search) |
                Q(description__icontains=search) |
                Q(tags__name__icontains=search)
            ).distinct()
        
        if category_id:
            items = items.filter(category_id=category_id)
        
        if item_type:
            items = items.filter(type=item_type)
        
        # Pagination
        paginator = Paginator(items.order_by('-created_at'), per_page)
        page_obj = paginator.get_page(page)
        
        # Serialize items
        items_data = []
        for item in page_obj:
            item_data = {
                'id': item.id,
                'title': item.title,
                'description': item.description,
                'type': item.type,
                'status': item.status,
                'category': item.category.name if item.category else None,
                'owner': item.owner.username,
                'created_at': item.created_at.isoformat(),
                'location': item.last_seen_location_text or item.found_location_text,
                'tags': [tag.name for tag in item.tags.all()],
                'image_url': item.images.first().image.url if item.images.first() else None,
                'url': f'/items/{item.id}/'
            }
            items_data.append(item_data)
        
        return JsonResponse({
            'items': items_data,
            'pagination': {
                'current_page': page_obj.number,
                'total_pages': paginator.num_pages,
                'total_items': paginator.count,
                'has_next': page_obj.has_next(),
                'has_previous': page_obj.has_previous(),
            }
        })
    
    def post(self, request):
        return JsonResponse({'status': 'success'})


class MatchAPIView(LoginRequiredMixin, View):
    def get(self, request, item_id):
        item = get_object_or_404(Item, id=item_id)
        matches = matcher.find_matches(item, limit=5)
        
        # Format matches for JSON response
        matches_data = []
        for match_item, score, breakdown in matches:
            match_data = {
                'id': match_item.id,
                'title': match_item.title,
                'description': match_item.description,
                'type': match_item.type,
                'owner': match_item.owner.username,
                'score': round(score * 100, 1),
                'breakdown': breakdown,
                'image_url': match_item.images.first().image.url if match_item.images.first() else None,
                'url': f'/items/{match_item.id}/',
                'created_at': match_item.created_at.isoformat()
            }
            matches_data.append(match_data)
        
        return JsonResponse({'matches': matches_data})


class DuplicateAPIView(LoginRequiredMixin, View):
    def get(self, request, item_id):
        item = get_object_or_404(Item, id=item_id)
        report = duplicate_detector.get_duplicate_report(item)
        return JsonResponse(report)


class ClaimAPIView(LoginRequiredMixin, View):
    def get(self, request):
        # Get user's claims
        claims = Claim.objects.filter(claimant=request.user).select_related('item')
        
        claims_data = []
        for claim in claims:
            claim_data = {
                'id': claim.id,
                'item_title': claim.item.title,
                'item_id': claim.item.id,
                'status': claim.status,
                'created_at': claim.created_at.isoformat(),
                'url': f'/claims/{claim.id}/'
            }
            claims_data.append(claim_data)
        
        return JsonResponse({'claims': claims_data})
    
    def post(self, request):
        return JsonResponse({'status': 'success'})


class ClaimDecisionAPIView(LoginRequiredMixin, View):
    def post(self, request, claim_id):
        return JsonResponse({'status': 'success'})


class MessageAPIView(LoginRequiredMixin, View):
    def post(self, request):
        return JsonResponse({'status': 'success'})


class NotificationReadAPIView(LoginRequiredMixin, View):
    def post(self, request):
        notification_ids = request.POST.getlist('notification_ids')
        
        if notification_ids:
            Notification.objects.filter(
                id__in=notification_ids,
                user=request.user
            ).update(is_read=True)
        
        return JsonResponse({'status': 'success'})


class ReportAPIView(LoginRequiredMixin, View):
    def post(self, request):
        try:
            data = json.loads(request.body)
            
            report_type = data.get('type')
            reason = data.get('reason')
            item_id = data.get('item_id')
            user_id = data.get('user_id')
            
            if not report_type or not reason:
                return JsonResponse({'success': False, 'error': 'Missing required fields'})
            
            report_data = {
                'reporter': request.user,
                'report_type': report_type,
                'reason': reason
            }
            
            if item_id:
                item = get_object_or_404(Item, id=item_id)
                report_data['reported_item'] = item
            
            if user_id:
                from django.contrib.auth.models import User
                user = get_object_or_404(User, id=user_id)
                report_data['reported_user'] = user
            
            Report.objects.create(**report_data)
            
            return JsonResponse({'success': True, 'message': 'Report submitted successfully'})
            
        except json.JSONDecodeError:
            return JsonResponse({'success': False, 'error': 'Invalid JSON data'})
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})


class CategoryAPIView(LoginRequiredMixin, View):
    def get(self, request):
        categories = Category.objects.all()
        categories_data = [
            {
                'id': cat.id,
                'name': cat.name,
                'icon': cat.icon,
                'item_count': cat.items.filter(status='ACTIVE').count()
            }
            for cat in categories
        ]
        return JsonResponse({'categories': categories_data})


class TagAPIView(LoginRequiredMixin, View):
    def get(self, request):
        search = request.GET.get('search', '')
        tags = Tag.objects.all()
        
        if search:
            tags = tags.filter(name__icontains=search)
        
        tags_data = [
            {
                'id': tag.id,
                'name': tag.name,
                'usage_count': tag.items.filter(status='ACTIVE').count()
            }
            for tag in tags[:20]  # Limit to 20 results
        ]
        
        return JsonResponse({'tags': tags_data})


class MessageAPIView(LoginRequiredMixin, View):
    def get(self, request, claim_id):
        return JsonResponse({'messages': []})
    
    def post(self, request, claim_id):
        return JsonResponse({'status': 'success'})


class NotificationReadAPIView(LoginRequiredMixin, View):
    def post(self, request):
        return JsonResponse({'status': 'success'})


class ReportAPIView(LoginRequiredMixin, View):
    def post(self, request):
        return JsonResponse({'status': 'success'})
