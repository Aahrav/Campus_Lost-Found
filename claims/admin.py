from django.contrib import admin
from .models import Claim, ClaimProof, Message, OwnershipQuestion


class ClaimProofInline(admin.TabularInline):
    model = ClaimProof
    extra = 0
    readonly_fields = ['created_at']


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    readonly_fields = ['created_at']


@admin.register(Claim)
class ClaimAdmin(admin.ModelAdmin):
    list_display = ['item', 'claimer', 'status', 'created_at', 'updated_at']
    list_filter = ['status', 'created_at']
    search_fields = ['item__title', 'claimer__username']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [ClaimProofInline, MessageInline]
    
    fieldsets = (
        ('Claim Information', {
            'fields': ('item', 'claimer', 'status')
        }),
        ('Answers & Review', {
            'fields': ('answers_json', 'review_notes', 'reviewed_by')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


@admin.register(ClaimProof)
class ClaimProofAdmin(admin.ModelAdmin):
    list_display = ['claim', 'file_type', 'caption', 'created_at']
    list_filter = ['file_type', 'created_at']
    search_fields = ['claim__item__title', 'caption']
    readonly_fields = ['created_at']


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = ['claim', 'sender', 'is_system_message', 'created_at']
    list_filter = ['is_system_message', 'created_at']
    search_fields = ['claim__item__title', 'sender__username', 'body']
    readonly_fields = ['created_at']


@admin.register(OwnershipQuestion)
class OwnershipQuestionAdmin(admin.ModelAdmin):
    list_display = ['category', 'question_text', 'question_type', 'is_required', 'order']
    list_filter = ['category', 'question_type', 'is_required']
    search_fields = ['question_text']
    list_editable = ['order', 'is_required']
