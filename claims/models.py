from django.db import models
from django.contrib.auth.models import User
from items.models import Item


class Claim(models.Model):
    """Claims made on found items"""
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending Review'),
        ('ACCEPTED', 'Accepted'),
        ('REJECTED', 'Rejected'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name='claims')
    claimer = models.ForeignKey(User, on_delete=models.CASCADE, related_name='claims')
    answers_json = models.JSONField()  # Store ownership quiz answers
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    review_notes = models.TextField(blank=True, null=True)
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_claims')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'claims_claim'
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['created_at']),
            models.Index(fields=['item', 'status']),
        ]
        ordering = ['-created_at']
        unique_together = ['item', 'claimer']  # One claim per user per item
    
    def __str__(self):
        return f"Claim by {self.claimer.username} for {self.item.title}"
    
    def can_be_reviewed_by(self, user):
        """Check if user can review this claim"""
        return (user == self.item.owner or 
                user.profile.role == 'moderator' or 
                user.is_staff)


class ClaimProof(models.Model):
    """Proof files uploaded with claims"""
    claim = models.ForeignKey(Claim, on_delete=models.CASCADE, related_name='proofs')
    file = models.FileField(upload_to='claim_proofs/')
    caption = models.CharField(max_length=200, blank=True, null=True)
    file_type = models.CharField(max_length=20)  # 'image', 'document', etc.
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'claims_claimproof'
        ordering = ['created_at']
    
    def __str__(self):
        return f"Proof for claim {self.claim.id}"


class Message(models.Model):
    """Messages in claim threads"""
    claim = models.ForeignKey(Claim, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(User, on_delete=models.CASCADE)
    body = models.TextField()
    is_system_message = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'claims_message'
        ordering = ['created_at']
    
    def __str__(self):
        return f"Message from {self.sender.username} in claim {self.claim.id}"


class OwnershipQuestion(models.Model):
    """Template questions for ownership verification"""
    
    QUESTION_TYPES = [
        ('text', 'Text Answer'),
        ('choice', 'Multiple Choice'),
        ('date', 'Date'),
        ('location', 'Location'),
    ]
    
    category = models.ForeignKey('items.Category', on_delete=models.CASCADE, related_name='questions')
    question_text = models.CharField(max_length=300)
    question_type = models.CharField(max_length=20, choices=QUESTION_TYPES, default='text')
    choices = models.JSONField(blank=True, null=True)  # For multiple choice questions
    is_required = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'claims_ownershipquestion'
        ordering = ['category', 'order']
    
    def __str__(self):
        return f"{self.category.name}: {self.question_text}"
