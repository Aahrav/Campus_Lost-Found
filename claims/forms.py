from django import forms
from django.contrib.auth.models import User
from .models import Claim, ClaimProof, Message


class ClaimForm(forms.ModelForm):
    explanation = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'Please explain why you believe this item belongs to you. Provide as much detail as possible to help verify your claim.',
            'required': True
        }),
        label='Why do you believe this item is yours?'
    )
    
    class Meta:
        model = Claim
        fields = []  # We'll handle the explanation separately


class ClaimProofForm(forms.ModelForm):
    class Meta:
        model = ClaimProof
        fields = ['file', 'caption']
        widgets = {
            'file': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*,application/pdf'
            }),
            'caption': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Describe this proof'
            })
        }


class OwnershipAnswerForm(forms.Form):
    def __init__(self, *args, questions=None, **kwargs):
        super().__init__(*args, **kwargs)
        
        if questions:
            for question in questions:
                field_name = f'question_{question.id}'
                
                if question.question_type == 'text':
                    self.fields[field_name] = forms.CharField(
                        label=question.question_text,
                        widget=forms.TextInput(attrs={
                            'class': 'form-control',
                            'placeholder': 'Your answer...'
                        }),
                        required=True
                    )
                elif question.question_type == 'choice':
                    # For future implementation of multiple choice questions
                    self.fields[field_name] = forms.CharField(
                        label=question.question_text,
                        widget=forms.TextInput(attrs={
                            'class': 'form-control',
                            'placeholder': 'Your answer...'
                        }),
                        required=True
                    )


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ['body']
        widgets = {
            'body': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Type your message...',
                'required': True
            })
        }
        labels = {
            'body': ''
        }


class ClaimDecisionForm(forms.Form):
    DECISION_CHOICES = [
        ('approve', 'Approve Claim'),
        ('reject', 'Reject Claim'),
        ('request_more_info', 'Request More Information')
    ]
    
    decision = forms.ChoiceField(
        choices=DECISION_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        required=True
    )
    
    reason = forms.CharField(
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 4,
            'placeholder': 'Please provide a reason for your decision...'
        }),
        required=True,
        label='Reason for Decision'
    )
