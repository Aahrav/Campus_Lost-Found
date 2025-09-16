from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


class Profile(models.Model):
    """Extended user profile for campus lost and found system"""
    
    ROLE_CHOICES = [
        ('student', 'Student'),
        ('staff', 'Staff'),
        ('moderator', 'Moderator'),
    ]
    
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='student')
    student_id = models.CharField(max_length=20, blank=True, null=True)
    staff_id = models.CharField(max_length=20, blank=True, null=True)
    phone = models.CharField(max_length=15, blank=True, null=True)
    department = models.CharField(max_length=100, blank=True, null=True)
    trust_score = models.FloatField(default=0.0)
    verified_email_domain = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'accounts_profile'
        indexes = [
            models.Index(fields=['role']),
            models.Index(fields=['trust_score']),
        ]
    
    def __str__(self):
        return f"{self.user.username} ({self.get_role_display()})"
    
    def get_trust_badge(self):
        """Return trust badge based on trust score"""
        if self.trust_score >= 10:
            return "Community Helper"
        elif self.trust_score >= 5:
            return "Fast Responder"
        elif self.trust_score >= 2:
            return "Honest Finder"
        return None
    
    def increment_trust_score(self, amount=1.0):
        """Increment trust score safely"""
        self.trust_score += amount
        self.save(update_fields=['trust_score'])


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """Create profile when user is created"""
    if created:
        Profile.objects.create(user=instance)


@receiver(post_save, sender=User)
def save_user_profile(sender, instance, **kwargs):
    """Save profile when user is saved"""
    if hasattr(instance, 'profile'):
        instance.profile.save()
