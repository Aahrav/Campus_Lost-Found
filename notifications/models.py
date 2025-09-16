from django.db import models
from django.contrib.auth.models import User


class Notification(models.Model):
    """In-app notifications for users"""
    
    TYPE_CHOICES = [
        ('MATCH_FOUND', 'Match Found'),
        ('CLAIM_CREATED', 'Claim Created'),
        ('CLAIM_DECISION', 'Claim Decision'),
        ('MESSAGE_RECEIVED', 'Message Received'),
        ('ITEM_ARCHIVED', 'Item Archived'),
        ('TRUST_SCORE_UPDATE', 'Trust Score Updated'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    type = models.CharField(max_length=30, choices=TYPE_CHOICES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    payload_json = models.JSONField(blank=True, null=True)  # Additional data
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'notifications_notification'
        indexes = [
            models.Index(fields=['user', 'is_read']),
            models.Index(fields=['created_at']),
        ]
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Notification for {self.user.username}: {self.title}"


class Report(models.Model):
    """Reports for abuse/spam content"""
    
    REASON_CHOICES = [
        ('SPAM', 'Spam'),
        ('INAPPROPRIATE', 'Inappropriate Content'),
        ('FAKE', 'Fake Item'),
        ('DUPLICATE', 'Duplicate'),
        ('OTHER', 'Other'),
    ]
    
    TARGET_CHOICES = [
        ('ITEM', 'Item'),
        ('MESSAGE', 'Message'),
        ('USER', 'User'),
    ]
    
    reporter = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reports_made')
    target_type = models.CharField(max_length=20, choices=TARGET_CHOICES)
    target_id = models.PositiveIntegerField()
    reason = models.CharField(max_length=20, choices=REASON_CHOICES)
    description = models.TextField(blank=True, null=True)
    is_resolved = models.BooleanField(default=False)
    resolved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reports_resolved')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'notifications_report'
        indexes = [
            models.Index(fields=['target_type', 'target_id']),
            models.Index(fields=['is_resolved']),
        ]
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Report by {self.reporter.username} - {self.get_reason_display()}"
