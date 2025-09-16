from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from items.models import Item, Category, Tag
from claims.models import Claim
from accounts.models import Profile
import json


class HomeViewTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@college.edu',
            password='testpass123'
        )
        
    def test_home_page_loads(self):
        """Test that home page loads successfully"""
        response = self.client.get(reverse('items:home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Campus Lost & Found')


class ItemViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@college.edu',
            password='testpass123'
        )
        self.category = Category.objects.create(
            name='Electronics',
            icon='📱'
        )
        self.item = Item.objects.create(
            owner=self.user,
            type='LOST',
            title='Lost iPhone',
            description='Black iPhone 13 Pro',
            category=self.category
        )
    
    def test_item_list_view(self):
        """Test item list view"""
        response = self.client.get(reverse('items:item_list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.item.title)
    
    def test_item_detail_view(self):
        """Test item detail view"""
        response = self.client.get(reverse('items:item_detail', args=[self.item.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.item.title)
        self.assertContains(response, self.item.description)
    
    def test_item_create_view_requires_login(self):
        """Test that item creation requires login"""
        response = self.client.get(reverse('items:item_create'))
        self.assertRedirects(response, '/accounts/login/?next=/items/create/')
    
    def test_item_create_view_authenticated(self):
        """Test item creation when authenticated"""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(reverse('items:item_create'))
        self.assertEqual(response.status_code, 200)
    
    def test_item_creation_post(self):
        """Test creating an item via POST"""
        self.client.login(username='testuser', password='testpass123')
        data = {
            'type': 'FOUND',
            'title': 'Found Wallet',
            'description': 'Brown leather wallet found in library',
            'category': self.category.id,
        }
        response = self.client.post(reverse('items:item_create'), data)
        self.assertEqual(response.status_code, 302)  # Redirect after successful creation
        
        # Check that item was created
        self.assertTrue(Item.objects.filter(title='Found Wallet').exists())


class ClaimViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.owner = User.objects.create_user(
            username='owner',
            email='owner@college.edu',
            password='testpass123'
        )
        self.claimer = User.objects.create_user(
            username='claimer',
            email='claimer@college.edu',
            password='testpass123'
        )
        self.item = Item.objects.create(
            owner=self.owner,
            type='FOUND',
            title='Found Phone',
            description='Samsung Galaxy S21'
        )
    
    def test_claim_create_requires_login(self):
        """Test that claim creation requires login"""
        response = self.client.get(reverse('claims:claim_create', args=[self.item.id]))
        self.assertRedirects(response, f'/accounts/login/?next=/claims/create/{self.item.id}/')
    
    def test_claim_create_view(self):
        """Test claim creation view"""
        self.client.login(username='claimer', password='testpass123')
        response = self.client.get(reverse('claims:claim_create', args=[self.item.id]))
        self.assertEqual(response.status_code, 200)
    
    def test_cannot_claim_own_item(self):
        """Test that users cannot claim their own items"""
        self.client.login(username='owner', password='testpass123')
        response = self.client.get(reverse('claims:claim_create', args=[self.item.id]))
        self.assertRedirects(response, reverse('items:item_detail', args=[self.item.id]))
    
    def test_claim_creation_post(self):
        """Test creating a claim via POST"""
        self.client.login(username='claimer', password='testpass123')
        data = {
            'explanation': 'This is my phone, I lost it yesterday'
        }
        response = self.client.post(reverse('claims:claim_create', args=[self.item.id]), data)
        
        # Should redirect to claim detail after successful creation
        self.assertEqual(response.status_code, 302)
        
        # Check that claim was created
        self.assertTrue(Claim.objects.filter(item=self.item, claimer=self.claimer).exists())


class APIViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@college.edu',
            password='testpass123'
        )
        self.category = Category.objects.create(
            name='Electronics',
            icon='📱'
        )
        self.item = Item.objects.create(
            owner=self.user,
            type='LOST',
            title='Lost iPhone',
            description='Black iPhone 13 Pro',
            category=self.category
        )
    
    def test_items_api_requires_login(self):
        """Test that API endpoints require authentication"""
        response = self.client.get('/api/items/')
        self.assertEqual(response.status_code, 302)  # Redirect to login
    
    def test_items_api_authenticated(self):
        """Test items API when authenticated"""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get('/api/items/')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.content)
        self.assertIn('items', data)
        self.assertIn('pagination', data)
    
    def test_matches_api(self):
        """Test matches API endpoint"""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get(f'/api/items/{self.item.id}/matches/')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.content)
        self.assertIn('matches', data)
    
    def test_categories_api(self):
        """Test categories API endpoint"""
        self.client.login(username='testuser', password='testpass123')
        response = self.client.get('/api/categories/')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.content)
        self.assertIn('categories', data)
        self.assertEqual(len(data['categories']), 1)
        self.assertEqual(data['categories'][0]['name'], 'Electronics')


class AuthenticationViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
    
    def test_registration_view(self):
        """Test user registration"""
        response = self.client.get(reverse('accounts:register'))
        self.assertEqual(response.status_code, 200)
    
    def test_user_registration_post(self):
        """Test user registration via POST"""
        data = {
            'username': 'newuser',
            'email': 'newuser@college.edu',
            'password1': 'testpass123',
            'password2': 'testpass123'
        }
        response = self.client.post(reverse('accounts:register'), data)
        
        # Should redirect after successful registration
        self.assertEqual(response.status_code, 302)
        
        # Check that user was created
        self.assertTrue(User.objects.filter(username='newuser').exists())
        
        # Check that profile was created
        user = User.objects.get(username='newuser')
        self.assertTrue(hasattr(user, 'profile'))
    
    def test_login_view(self):
        """Test login view"""
        response = self.client.get(reverse('accounts:login'))
        self.assertEqual(response.status_code, 200)
    
    def test_user_login(self):
        """Test user login"""
        user = User.objects.create_user(
            username='testuser',
            email='test@college.edu',
            password='testpass123'
        )
        
        response = self.client.post(reverse('accounts:login'), {
            'username': 'testuser',
            'password': 'testpass123'
        })
        
        # Should redirect after successful login
        self.assertEqual(response.status_code, 302)


class ModerationViewsTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.moderator = User.objects.create_user(
            username='moderator',
            email='mod@college.edu',
            password='testpass123'
        )
        self.moderator.profile.role = 'moderator'
        self.moderator.profile.save()
        
        self.regular_user = User.objects.create_user(
            username='regular',
            email='regular@college.edu',
            password='testpass123'
        )
    
    def test_moderation_queue_requires_moderator(self):
        """Test that moderation queue requires moderator role"""
        self.client.login(username='regular', password='testpass123')
        response = self.client.get(reverse('moderation:queue'))
        self.assertEqual(response.status_code, 403)  # Forbidden
    
    def test_moderation_queue_moderator_access(self):
        """Test that moderators can access moderation queue"""
        self.client.login(username='moderator', password='testpass123')
        response = self.client.get(reverse('moderation:queue'))
        self.assertEqual(response.status_code, 200)


class SecurityTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@college.edu',
            password='testpass123'
        )
    
    def test_csrf_protection(self):
        """Test CSRF protection on forms"""
        self.client.login(username='testuser', password='testpass123')
        
        # Try to post without CSRF token
        data = {
            'type': 'LOST',
            'title': 'Test Item',
            'description': 'Test description'
        }
        response = self.client.post(reverse('items:item_create'), data)
        self.assertEqual(response.status_code, 403)  # CSRF failure
    
    def test_xss_protection(self):
        """Test XSS protection in content"""
        self.client.login(username='testuser', password='testpass123')
        
        # Get CSRF token
        response = self.client.get(reverse('items:item_create'))
        csrf_token = response.context['csrf_token']
        
        # Try to create item with script tag
        data = {
            'type': 'LOST',
            'title': '<script>alert("xss")</script>',
            'description': 'Normal description',
            'csrfmiddlewaretoken': csrf_token
        }
        response = self.client.post(reverse('items:item_create'), data)
        
        # Should still create the item but escape the content
        if response.status_code == 302:  # Successful creation
            item = Item.objects.filter(title__contains='script').first()
            if item:
                # Content should be escaped in templates
                detail_response = self.client.get(reverse('items:item_detail', args=[item.id]))
                self.assertNotContains(detail_response, '<script>')


class PerformanceTest(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@college.edu',
            password='testpass123'
        )
        
        # Create multiple items for testing
        for i in range(50):
            Item.objects.create(
                owner=self.user,
                type='LOST' if i % 2 == 0 else 'FOUND',
                title=f'Test Item {i}',
                description=f'Description for item {i}'
            )
    
    def test_item_list_pagination(self):
        """Test that item list handles large datasets with pagination"""
        response = self.client.get(reverse('items:item_list'))
        self.assertEqual(response.status_code, 200)
        
        # Should have pagination
        self.assertContains(response, 'pagination')
    
    def test_search_performance(self):
        """Test search functionality"""
        response = self.client.get(reverse('items:item_list') + '?q=Test')
        self.assertEqual(response.status_code, 200)
        
        # Should return results
        self.assertContains(response, 'Test Item')
