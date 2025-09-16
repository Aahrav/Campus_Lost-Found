from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils.text import slugify
import qrcode
from io import BytesIO
from django.core.files import File
import hashlib
import os


class Category(models.Model):
    """Categories for lost and found items"""
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    icon = models.CharField(max_length=50, blank=True, null=True)  # CSS class or emoji
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'items_category'
        verbose_name_plural = 'Categories'
        ordering = ['name']
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Tag(models.Model):
    """Tags for items to improve searchability"""
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(max_length=50, unique=True)
    usage_count = models.PositiveIntegerField(default=0)
    
    class Meta:
        db_table = 'items_tag'
        ordering = ['-usage_count', 'name']
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Item(models.Model):
    """Main model for lost and found items"""
    
    TYPE_CHOICES = [
        ('LOST', 'Lost'),
        ('FOUND', 'Found'),
    ]
    
    STATUS_CHOICES = [
        ('OPEN', 'Open'),
        ('MATCHED', 'Matched'),
        ('CLAIM_APPROVED', 'Claim Approved'),
        ('RETURNED', 'Returned'),
        ('ARCHIVED', 'Archived'),
    ]
    
    # Basic information
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='items')
    type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, blank=True)
    description = models.TextField()
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True)
    tags = models.ManyToManyField(Tag, blank=True)
    
    # Unique identifiers
    serial_number = models.CharField(max_length=100, blank=True, null=True)
    unique_marks = models.TextField(blank=True, null=True)
    
    # Location information
    last_seen_location_text = models.CharField(max_length=200, blank=True, null=True)
    found_location_text = models.CharField(max_length=200, blank=True, null=True)
    location_lat = models.FloatField(blank=True, null=True)
    location_lng = models.FloatField(blank=True, null=True)
    
    # Date information
    date_lost = models.DateTimeField(blank=True, null=True)
    date_found = models.DateTimeField(blank=True, null=True)
    
    # Status and management
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='OPEN')
    held_at_campus_desk = models.BooleanField(default=False)
    campus_desk_ref = models.CharField(max_length=50, blank=True, null=True)
    
    # QR Code
    qr_code_image = models.ImageField(upload_to='qr_codes/', blank=True, null=True)
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'items_item'
        indexes = [
            models.Index(fields=['type', 'status']),
            models.Index(fields=['created_at']),
            models.Index(fields=['category']),
            models.Index(fields=['status']),
        ]
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.get_type_display()}: {self.title}"
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(f"{self.title}-{self.pk or 'new'}")
        
        # Generate QR code if item is being created
        is_new = self.pk is None
        super().save(*args, **kwargs)
        
        if is_new or not self.qr_code_image:
            self.generate_qr_code()
    
    def generate_qr_code(self):
        """Generate QR code for the item"""
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        item_url = f"http://localhost:8000{self.get_absolute_url()}"
        qr.add_data(item_url)
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        buffer = BytesIO()
        img.save(buffer, format='PNG')
        buffer.seek(0)
        
        filename = f"qr_{self.pk}.png"
        self.qr_code_image.save(filename, File(buffer), save=False)
        self.save(update_fields=['qr_code_image'])
    
    def get_absolute_url(self):
        return reverse('items:item_detail', kwargs={'pk': self.pk, 'slug': self.slug})
    
    def get_location_text(self):
        """Get appropriate location text based on item type"""
        if self.type == 'LOST':
            return self.last_seen_location_text
        return self.found_location_text
    
    def get_date(self):
        """Get appropriate date based on item type"""
        if self.type == 'LOST':
            return self.date_lost
        return self.date_found


class ItemImage(models.Model):
    """Images associated with items"""
    item = models.ForeignKey(Item, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='item_images/')
    blurred_image = models.ImageField(upload_to='item_images/blurred/', blank=True, null=True)
    caption = models.CharField(max_length=200, blank=True, null=True)
    hash = models.CharField(max_length=64, blank=True, null=True)  # For duplicate detection
    is_primary = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'items_itemimage'
        ordering = ['-is_primary', 'created_at']
    
    def __str__(self):
        return f"Image for {self.item.title}"
    
    def save(self, *args, **kwargs):
        # Generate hash for duplicate detection
        if self.image and not self.hash:
            self.hash = self.generate_image_hash()
        super().save(*args, **kwargs)
    
    def generate_image_hash(self):
        """Generate a simple hash for duplicate detection"""
        if self.image:
            self.image.seek(0)
            content = self.image.read()
            return hashlib.md5(content).hexdigest()
        return None


class AuditLog(models.Model):
    """Audit trail for all item and claim actions"""
    
    ACTION_CHOICES = [
        ('ITEM_CREATED', 'Item Created'),
        ('ITEM_UPDATED', 'Item Updated'),
        ('ITEM_STATUS_CHANGED', 'Item Status Changed'),
        ('CLAIM_CREATED', 'Claim Created'),
        ('CLAIM_APPROVED', 'Claim Approved'),
        ('CLAIM_REJECTED', 'Claim Rejected'),
        ('MESSAGE_SENT', 'Message Sent'),
        ('ITEM_ARCHIVED', 'Item Archived'),
    ]
    
    actor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=30, choices=ACTION_CHOICES)
    target_type = models.CharField(max_length=50)  # 'Item', 'Claim', etc.
    target_id = models.PositiveIntegerField()
    diff_json = models.JSONField(blank=True, null=True)  # Store changes
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'items_auditlog'
        indexes = [
            models.Index(fields=['target_type', 'target_id']),
            models.Index(fields=['created_at']),
        ]
        ordering = ['-created_at']
    
    def __str__(self):
        actor_name = self.actor.username if self.actor else 'System'
        return f"{actor_name} - {self.get_action_display()}"
