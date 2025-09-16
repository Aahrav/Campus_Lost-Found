from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import View
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from django.db import transaction

from items.models import Item
from .models import Claim, ClaimProof, Message, OwnershipQuestion
from .forms import ClaimForm, ClaimProofForm, OwnershipAnswerForm, MessageForm, ClaimDecisionForm
from notifications.models import Notification


class ClaimDetailView(LoginRequiredMixin, View):
    def get(self, request, claim_id):
        claim = get_object_or_404(Claim, id=claim_id)
        
        # Check if user has permission to view this claim
        if not (claim.claimer == request.user or claim.item.owner == request.user or 
                request.user.profile.role in ['moderator', 'staff']):
            messages.error(request, 'You do not have permission to view this claim.')
            return redirect('items:home')
        
        messages_list = claim.messages.all().order_by('created_at')
        proofs = claim.proofs.all()
        message_form = MessageForm()
        
        context = {
            'claim': claim,
            'messages': messages_list,
            'proofs': proofs,
            'message_form': message_form,
            'can_make_decision': claim.item.owner == request.user or request.user.profile.role in ['moderator', 'staff'],
            'decision_form': ClaimDecisionForm() if claim.item.owner == request.user else None
        }
        
        return render(request, 'claims/claim_detail.html', context)
    
    def post(self, request, claim_id):
        claim = get_object_or_404(Claim, id=claim_id)
        
        # Handle new message
        if 'send_message' in request.POST:
            message_form = MessageForm(request.POST)
            if message_form.is_valid():
                message = message_form.save(commit=False)
                message.claim = claim
                message.sender = request.user
                message.save()
                
                # Create notification for the other party
                recipient = claim.item.owner if request.user == claim.claimer else claim.claimer
                Notification.objects.create(
                    user=recipient,
                    type='MESSAGE_RECEIVED',
                    title='New message in claim',
                    message=f'New message from {request.user.get_full_name() or request.user.username}',
                    payload_json={'claim_id': claim.id, 'item_id': claim.item.id}
                )
                
                messages.success(request, 'Message sent successfully.')
                return redirect('claims:claim_detail', claim_id=claim.id)
        
        return self.get(request, claim_id)


class ClaimCreateView(LoginRequiredMixin, View):
    def get(self, request, item_id):
        item = get_object_or_404(Item, id=item_id)
        
        # Check if user can claim this item
        if item.owner == request.user:
            messages.error(request, 'You cannot claim your own item.')
            return redirect('items:item_detail', item_id=item.id)
        
        if item.status != 'ACTIVE':
            messages.error(request, 'This item is no longer available for claims.')
            return redirect('items:item_detail', item_id=item.id)
        
        # Check if user already has a pending claim
        existing_claim = Claim.objects.filter(item=item, claimer=request.user, status='PENDING').first()
        if existing_claim:
            messages.info(request, 'You already have a pending claim for this item.')
            return redirect('claims:claim_detail', claim_id=existing_claim.id)
        
        # Get ownership questions for this category
        questions = []
        if item.category:
            questions = OwnershipQuestion.objects.filter(category=item.category).order_by('order')
        
        claim_form = ClaimForm()
        ownership_form = OwnershipAnswerForm(questions=questions)
        proof_form = ClaimProofForm()
        
        context = {
            'item': item,
            'claim_form': claim_form,
            'ownership_form': ownership_form,
            'proof_form': proof_form,
            'questions': questions
        }
        
        return render(request, 'claims/claim_create.html', context)
    
    def post(self, request, item_id):
        item = get_object_or_404(Item, id=item_id)
        
        # Get ownership questions for this category
        questions = []
        if item.category:
            questions = OwnershipQuestion.objects.filter(category=item.category).order_by('order')
        
        claim_form = ClaimForm(request.POST)
        ownership_form = OwnershipAnswerForm(request.POST, questions=questions)
        
        if claim_form.is_valid() and ownership_form.is_valid():
            with transaction.atomic():
                # Create the claim
                claim = Claim()
                claim.item = item
                claim.claimer = request.user
                
                # Store ownership answers and explanation
                answers = {'explanation': claim_form.cleaned_data['explanation']}
                for question in questions:
                    field_name = f'question_{question.id}'
                    if field_name in ownership_form.cleaned_data:
                        answers[str(question.id)] = ownership_form.cleaned_data[field_name]
                claim.answers_json = answers
                
                claim.save()
                
                # Create notification for item owner
                Notification.objects.create(
                    user=item.owner,
                    type='CLAIM_CREATED',
                    title='New claim submitted',
                    message=f'{request.user.get_full_name() or request.user.username} has submitted a claim for your item "{item.title}"',
                    payload_json={'claim_id': claim.id, 'item_id': item.id}
                )
                
                messages.success(request, 'Your claim has been submitted successfully. The item owner will be notified.')
                return redirect('claims:claim_detail', claim_id=claim.id)
        
        context = {
            'item': item,
            'claim_form': claim_form,
            'ownership_form': ownership_form,
            'proof_form': ClaimProofForm(),
            'questions': questions
        }
        
        return render(request, 'claims/claim_create.html', context)


class ClaimDecisionView(LoginRequiredMixin, View):
    def post(self, request, claim_id):
        claim = get_object_or_404(Claim, id=claim_id)
        
        # Check if user has permission to make decisions
        if not (claim.item.owner == request.user or request.user.profile.role in ['moderator', 'staff']):
            return JsonResponse({'success': False, 'error': 'Permission denied'})
        
        decision_form = ClaimDecisionForm(request.POST)
        
        if decision_form.is_valid():
            decision = decision_form.cleaned_data['decision']
            reason = decision_form.cleaned_data['reason']
            
            with transaction.atomic():
                if decision == 'approve':
                    claim.status = 'APPROVED'
                    claim.item.status = 'CLAIMED'
                    claim.item.save()
                    
                    # Create notification for claimant
                    Notification.objects.create(
                        user=claim.claimer,
                        type='CLAIM_DECISION',
                        title='Claim approved',
                        message=f'Your claim for "{claim.item.title}" has been approved. {reason}',
                        payload_json={'claim_id': claim.id, 'item_id': claim.item.id, 'decision': 'approved'}
                    )
                    
                elif decision == 'reject':
                    claim.status = 'REJECTED'
                    
                    # Create notification for claimant
                    Notification.objects.create(
                        user=claim.claimer,
                        type='CLAIM_DECISION',
                        title='Claim rejected',
                        message=f'Your claim for "{claim.item.title}" has been rejected. {reason}',
                        payload_json={'claim_id': claim.id, 'item_id': claim.item.id, 'decision': 'rejected'}
                    )
                
                elif decision == 'request_more_info':
                    claim.status = 'PENDING'
                    
                    # Create a message in the claim thread
                    Message.objects.create(
                        claim=claim,
                        sender=request.user,
                        body=f'More information requested: {reason}',
                        is_system_message=True
                    )
                    
                    # Create notification for claimant
                    Notification.objects.create(
                        user=claim.claimer,
                        type='MESSAGE_RECEIVED',
                        title='More information requested',
                        message=f'The owner has requested more information about your claim for "{claim.item.title}"',
                        payload_json={'claim_id': claim.id, 'item_id': claim.item.id}
                    )
                
                claim.decision_reason = reason
                claim.decided_by = request.user
                claim.decided_at = timezone.now()
                claim.save()
            
            messages.success(request, f'Claim has been {decision.replace("_", " ")}.')
            return JsonResponse({'success': True, 'redirect': f'/claims/{claim.id}/'})
        
        return JsonResponse({'success': False, 'errors': decision_form.errors})


class AddProofView(LoginRequiredMixin, View):
    def post(self, request, claim_id):
        claim = get_object_or_404(Claim, id=claim_id)
        
        # Check if user can add proof (only claimant can add proof)
        if claim.claimer != request.user:
            return JsonResponse({'success': False, 'error': 'Permission denied'})
        
        proof_form = ClaimProofForm(request.POST, request.FILES)
        
        if proof_form.is_valid():
            proof = proof_form.save(commit=False)
            proof.claim = claim
            proof.save()
            
            # Create notification for item owner
            Notification.objects.create(
                user=claim.item.owner,
                type='MESSAGE_RECEIVED',
                title='New proof added to claim',
                message=f'{request.user.get_full_name() or request.user.username} has added new proof to their claim for "{claim.item.title}"',
                payload_json={'claim_id': claim.id, 'item_id': claim.item.id}
            )
            
            return JsonResponse({'success': True, 'message': 'Proof added successfully'})
        
        return JsonResponse({'success': False, 'errors': proof_form.errors})
