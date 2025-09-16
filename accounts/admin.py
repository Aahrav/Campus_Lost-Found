from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import Profile


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    verbose_name_plural = 'Profile'


class UserAdmin(BaseUserAdmin):
    inlines = (ProfileInline,)


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'student_id', 'staff_id', 'trust_score', 'verified_email_domain']
    list_filter = ['role', 'verified_email_domain', 'created_at']
    search_fields = ['user__username', 'user__email', 'student_id', 'staff_id']
    readonly_fields = ['created_at', 'updated_at']
    
    fieldsets = (
        ('User Information', {
            'fields': ('user', 'role')
        }),
        ('Identification', {
            'fields': ('student_id', 'staff_id', 'phone', 'department')
        }),
        ('Trust & Verification', {
            'fields': ('trust_score', 'verified_email_domain')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


# Re-register UserAdmin
admin.site.unregister(User)
admin.site.register(User, UserAdmin)
