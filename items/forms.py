from django import forms
from django.core.exceptions import ValidationError
from .models import Item, Category, Tag


class ItemForm(forms.ModelForm):
    """Form for creating and editing items"""
    
    class Meta:
        model = Item
        fields = [
            'type', 'title', 'description', 'category', 'tags',
            'serial_number', 'unique_marks', 'last_seen_location_text',
            'found_location_text', 'date_lost', 'date_found'
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'unique_marks': forms.Textarea(attrs={'rows': 3}),
            'date_lost': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'date_found': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'tags': forms.CheckboxSelectMultiple(),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = Category.objects.all()
        self.fields['tags'].queryset = Tag.objects.all()
        
        # Make certain fields required based on item type
        if 'type' in self.data:
            item_type = self.data.get('type')
            if item_type == 'LOST':
                self.fields['date_lost'].required = True
                self.fields['last_seen_location_text'].required = True
            elif item_type == 'FOUND':
                self.fields['date_found'].required = True
                self.fields['found_location_text'].required = True
    
    def clean_title(self):
        title = self.cleaned_data.get('title')
        if title and len(title.strip()) < 3:
            raise ValidationError("Title must be at least 3 characters long.")
        return title.strip() if title else title
    
    def clean_description(self):
        description = self.cleaned_data.get('description')
        if description and len(description.strip()) < 10:
            raise ValidationError("Description must be at least 10 characters long.")
        return description.strip() if description else description
    
    def clean(self):
        cleaned_data = super().clean()
        item_type = cleaned_data.get('type')
        date_lost = cleaned_data.get('date_lost')
        date_found = cleaned_data.get('date_found')
        
        # Validate date fields based on item type
        if item_type == 'LOST' and not date_lost:
            raise ValidationError("Date lost is required for lost items.")
        elif item_type == 'FOUND' and not date_found:
            raise ValidationError("Date found is required for found items.")
        
        return cleaned_data