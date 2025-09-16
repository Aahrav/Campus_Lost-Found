from django.contrib import admin
from .models import Item, Category, Tag, ItemImage, AuditLog


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'created_at']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name']


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'usage_count']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name']
    readonly_fields = ['usage_count']


class ItemImageInline(admin.TabularInline):
    model = ItemImage
    extra = 1
    fields = ['image', 'caption', 'is_primary']


@admin.register(Item)
class ItemAdmin(admin.ModelAdmin):
    list_display = ['title', 'type', 'status', 'owner', 'category', 'created_at']
    list_filter = ['type', 'status', 'category', 'created_at']
    search_fields = ['title', 'description', 'owner__username']
    readonly_fields = ['slug', 'qr_code_image', 'created_at', 'updated_at']
    inlines = [ItemImageInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('owner', 'type', 'title', 'slug', 'description', 'category', 'tags')
        }),
        ('Identification', {
            'fields': ('serial_number', 'unique_marks')
        }),
        ('Location & Date', {
            'fields': ('last_seen_location_text', 'found_location_text', 'location_lat', 'location_lng', 'date_lost', 'date_found')
        }),
        ('Status & Management', {
            'fields': ('status', 'held_at_campus_desk', 'campus_desk_ref')
        }),
        ('System', {
            'fields': ('qr_code_image', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


@admin.register(ItemImage)
class ItemImageAdmin(admin.ModelAdmin):
    list_display = ['item', 'caption', 'is_primary', 'created_at']
    list_filter = ['is_primary', 'created_at']
    search_fields = ['item__title', 'caption']


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ['actor', 'action', 'target_type', 'target_id', 'created_at']
    list_filter = ['action', 'target_type', 'created_at']
    search_fields = ['actor__username']
    readonly_fields = ['actor', 'action', 'target_type', 'target_id', 'diff_json', 'created_at']
