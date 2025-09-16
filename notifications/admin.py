from django.contrib import admin
from .models import Notification, Report


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['user', 'type', 'title', 'is_read', 'created_at']
    list_filter = ['type', 'is_read', 'created_at']
    search_fields = ['user__username', 'title', 'message']
    readonly_fields = ['created_at']
    
    fieldsets = (
        ('Notification Details', {
            'fields': ('user', 'type', 'title', 'message', 'is_read')
        }),
        ('Additional Data', {
            'fields': ('payload_json',),
            'classes': ('collapse',)
        }),
        ('Timestamp', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        })
    )


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = ['reporter', 'target_type', 'target_id', 'reason', 'is_resolved', 'created_at']
    list_filter = ['target_type', 'reason', 'is_resolved', 'created_at']
    search_fields = ['reporter__username', 'description']
    readonly_fields = ['created_at']
    
    fieldsets = (
        ('Report Details', {
            'fields': ('reporter', 'target_type', 'target_id', 'reason', 'description')
        }),
        ('Resolution', {
            'fields': ('is_resolved', 'resolved_by')
        }),
        ('Timestamp', {
            'fields': ('created_at',),
            'classes': ('collapse',)
        })
    )
