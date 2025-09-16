from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import View
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.utils import timezone
from django.db import transaction
import csv
import json
from io import StringIO

from items.models import Item, Category, Tag
from claims.models import Claim
from notifications.models import Report, Notification
from accounts.models import Profile


class ModeratorRequiredMixin(UserPassesTestMixin):
    def test_func(self):
        if not self.request.user.is_authenticated:
            return False
        
        # Allow superusers and staff users
        if self.request.user.is_superuser or self.request.user.is_staff:
            return True
            
        # Check profile role
        try:
            return self.request.user.profile.role in ['moderator', 'staff']
        except:
            return False


class ModerationQueueView(ModeratorRequiredMixin, View):
    def get(self, request):
        # Get filter parameters
        filter_type = request.GET.get('type', 'all')
        status = request.GET.get('status', 'all')
        search = request.GET.get('search', '')

        # Base querysets
        items = Item.objects.select_related('owner', 'category').prefetch_related('tags')
        claims = Claim.objects.select_related('item', 'claimer', 'item__owner')
        reports = Report.objects.select_related('reporter', 'resolved_by')

        # Apply filters
        if filter_type == 'items':
            if status != 'all':
                items = items.filter(status=status.upper())
            if search:
                items = items.filter(
                    Q(title__icontains=search) |
                    Q(description__icontains=search) |
                    Q(owner__username__icontains=search)
                )

        elif filter_type == 'claims':
            if status != 'all':
                claims = claims.filter(status=status.upper())
            if search:
                claims = claims.filter(
                    Q(item__title__icontains=search) |
                    Q(claimer__username__icontains=search) |
                    Q(review_notes__icontains=search)
                )

        elif filter_type == 'reports':
            if status != 'all':
                # Map status to is_resolved field
                if status.lower() == 'resolved':
                    reports = reports.filter(is_resolved=True)
                elif status.lower() == 'pending':
                    reports = reports.filter(is_resolved=False)
            if search:
                reports = reports.filter(
                    Q(reason__icontains=search) |
                    Q(reporter__username__icontains=search) |
                    Q(description__icontains=search)
                )

        # Pagination
        items_paginator = Paginator(items.order_by('-created_at'), 10)
        claims_paginator = Paginator(claims.order_by('-created_at'), 10)
        reports_paginator = Paginator(reports.order_by('-created_at'), 10)

        page = request.GET.get('page', 1)
        items_page = items_paginator.get_page(page)
        claims_page = claims_paginator.get_page(page)
        reports_page = reports_paginator.get_page(page)

        # Statistics
        stats = {
            'total_items': Item.objects.count(),
            'pending_claims': Claim.objects.filter(status='PENDING').count(),
            'open_reports': Report.objects.filter(is_resolved=False).count(),
            'active_items': Item.objects.filter(status='OPEN').count(),
        }

        context = {
            'items': items_page,
            'claims': claims_page,
            'reports': reports_page,
            'stats': stats,
            'filter_type': filter_type,
            'status': status,
            'search': search,
        }

        return render(request, 'moderation/queue.html', context)

    def post(self, request):
        action = request.POST.get('action')
        item_ids = request.POST.getlist('item_ids')
        claim_ids = request.POST.getlist('claim_ids')
        report_ids = request.POST.getlist('report_ids')

        if action == 'bulk_approve_items':
            Item.objects.filter(id__in=item_ids).update(status='ACTIVE')
            messages.success(request, f'Approved {len(item_ids)} items.')

        elif action == 'bulk_reject_items':
            Item.objects.filter(id__in=item_ids).update(status='REJECTED')
            messages.success(request, f'Rejected {len(item_ids)} items.')

        elif action == 'bulk_approve_claims':
            with transaction.atomic():
                claims = Claim.objects.filter(id__in=claim_ids)
                for claim in claims:
                    claim.status = 'ACCEPTED'
                    claim.item.status = 'CLAIMED'
                    claim.reviewed_by = request.user
                    claim.save()
                    claim.item.save()
            messages.success(request, f'Approved {len(claim_ids)} claims.')

        elif action == 'bulk_reject_claims':
            Claim.objects.filter(id__in=claim_ids).update(
                status='REJECTED',
                reviewed_by=request.user
            )
            messages.success(request, f'Rejected {len(claim_ids)} claims.')

        elif action == 'bulk_resolve_reports':
            Report.objects.filter(id__in=report_ids).update(
                is_resolved=True,
                resolved_by=request.user
            )
            messages.success(request, f'Resolved {len(report_ids)} reports.')

        return redirect('moderation:queue')


class BulkUploadView(ModeratorRequiredMixin, View):
    def get(self, request):
        categories = Category.objects.all()
        tags = Tag.objects.all()

        context = {
            'categories': categories,
            'tags': tags,
        }

        return render(request, 'moderation/bulk_upload.html', context)

    def post(self, request):
        if 'csv_file' not in request.FILES:
            messages.error(request, 'Please select a CSV file to upload.')
            return redirect('moderation:bulk_upload')

        csv_file = request.FILES['csv_file']

        if not csv_file.name.endswith('.csv'):
            messages.error(request, 'Please upload a valid CSV file.')
            return redirect('moderation:bulk_upload')

        try:
            # Read CSV file
            file_data = csv_file.read().decode('utf-8')
            csv_data = csv.DictReader(StringIO(file_data))

            created_count = 0
            error_count = 0
            errors = []

            with transaction.atomic():
                for row_num, row in enumerate(csv_data, start=2):
                    try:
                        # Validate required fields
                        if not all([row.get('title'), row.get('type'), row.get('description')]):
                            errors.append(f'Row {row_num}: Missing required fields (title, type, description)')
                            error_count += 1
                            continue

                        # Get or create category
                        category = None
                        if row.get('category'):
                            category, _ = Category.objects.get_or_create(
                                name=row['category'],
                                defaults={'icon': ''}
                            )

                        # Create item
                        item = Item.objects.create(
                            owner=request.user,
                            type=row['type'].upper(),
                            title=row['title'],
                            description=row['description'],
                            category=category,
                            last_seen_location_text=row.get('location', ''),
                            found_location_text=row.get('location', ''),
                            date_lost=timezone.now() if row['type'].upper() == 'LOST' else None,
                            date_found=timezone.now() if row['type'].upper() == 'FOUND' else None,
                            serial_number=row.get('serial_number', ''),
                            unique_marks=row.get('unique_marks', ''),
                            held_at_campus_desk=row.get('held_at_campus_desk', '').lower() == 'true'
                        )

                        # Add tags
                        if row.get('tags'):
                            tag_names = [tag.strip() for tag in row['tags'].split(',')]
                            for tag_name in tag_names:
                                if tag_name:
                                    tag, _ = Tag.objects.get_or_create(name=tag_name.lower())
                                    item.tags.add(tag)

                        created_count += 1

                    except Exception as e:
                        errors.append(f'Row {row_num}: {str(e)}')
                        error_count += 1

            if created_count > 0:
                messages.success(request, f'Successfully created {created_count} items.')

            if error_count > 0:
                error_message = f'{error_count} errors occurred:\n' + '\n'.join(errors[:10])
                if len(errors) > 10:
                    error_message += f'\n... and {len(errors) - 10} more errors.'
                messages.error(request, error_message)

        except Exception as e:
            messages.error(request, f'Error processing CSV file: {str(e)}')

        return redirect('moderation:bulk_upload')


class ExportView(ModeratorRequiredMixin, View):
    def get(self, request):
        export_type = request.GET.get('type', 'items')
        format_type = request.GET.get('format', 'csv')

        if export_type == 'items':
            return self.export_items(format_type)
        elif export_type == 'claims':
            return self.export_claims(format_type)
        elif export_type == 'reports':
            return self.export_reports(format_type)
        else:
            return render(request, 'moderation/export.html')

    def export_items(self, format_type):
        items = Item.objects.select_related('owner', 'category').prefetch_related('tags')

        if format_type == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="items_export.csv"'

            writer = csv.writer(response)
            writer.writerow([
                'ID', 'Title', 'Type', 'Status', 'Category', 'Owner', 'Description',
                'Location', 'Date Created', 'Tags', 'Serial Number', 'Unique Marks'
            ])

            for item in items:
                writer.writerow([
                    item.id,
                    item.title,
                    item.get_type_display(),
                    item.get_status_display(),
                    item.category.name if item.category else '',
                    item.owner.username,
                    item.description,
                    item.last_seen_location_text or item.found_location_text,
                    item.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    ', '.join([tag.name for tag in item.tags.all()]),
                    item.serial_number,
                    item.unique_marks
                ])

            return response

        elif format_type == 'json':
            data = []
            for item in items:
                data.append({
                    'id': item.id,
                    'title': item.title,
                    'type': item.type,
                    'status': item.status,
                    'category': item.category.name if item.category else None,
                    'owner': item.owner.username,
                    'description': item.description,
                    'location': item.last_seen_location_text or item.found_location_text,
                    'created_at': item.created_at.isoformat(),
                    'tags': [tag.name for tag in item.tags.all()],
                    'serial_number': item.serial_number,
                    'unique_marks': item.unique_marks
                })

            response = HttpResponse(json.dumps(data, indent=2), content_type='application/json')
            response['Content-Disposition'] = 'attachment; filename="items_export.json"'
            return response

    def export_claims(self, format_type):
        claims = Claim.objects.select_related('item', 'claimer', 'reviewed_by')

        if format_type == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="claims_export.csv"'

            writer = csv.writer(response)
            writer.writerow([
                'ID', 'Item Title', 'Claimer', 'Status', 'Created At',
                'Reviewed By', 'Review Notes'
            ])

            for claim in claims:
                writer.writerow([
                    claim.id,
                    claim.item.title,
                    claim.claimer.username,
                    claim.get_status_display(),
                    claim.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    claim.reviewed_by.username if claim.reviewed_by else '',
                    claim.review_notes or ''
                ])

            return response

    def export_reports(self, format_type):
        reports = Report.objects.select_related('reporter', 'resolved_by')

        if format_type == 'csv':
            response = HttpResponse(content_type='text/csv')
            response['Content-Disposition'] = 'attachment; filename="reports_export.csv"'

            writer = csv.writer(response)
            writer.writerow([
                'ID', 'Reporter', 'Target Type', 'Target ID', 'Reason', 'Status', 'Created At',
                'Resolved By', 'Description'
            ])

            for report in reports:
                writer.writerow([
                    report.id,
                    report.reporter.username,
                    report.get_target_type_display(),
                    report.target_id,
                    report.get_reason_display(),
                    'Resolved' if report.is_resolved else 'Open',
                    report.created_at.strftime('%Y-%m-%d %H:%M:%S'),
                    report.resolved_by.username if report.resolved_by else '',
                    report.description or ''
                ])

            return response
