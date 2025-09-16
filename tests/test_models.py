from django.test import TestCase
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from items.models import Item, Category, Tag, ItemImage, AuditLog
from claims.models import Claim, ClaimProof, Message, OwnershipQuestion
from accounts.models import Profile
from notifications.models import Notification, Report


class ProfileModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@college.edu',
            password='testpass123'
        )
    
    def test_profile_creation(self):
        """Test that profile is automatically created for new users"""
        self.assertTrue(hasattr(self.user, 'profile'))
        self.assertEqual(self.user.profile.role, 'student')
        self.assertEqual(self.user.profile.trust_score, 0.0)
    
    def test_profile_str(self):
        """Test profile string representation"""
        expected = f"{self.user.username} - student"
        self.assertEqual(str(self.user.profile), expected)
    
    def test_email_domain_validation(self):
        """Test email domain verification"""
        profile = self.user.profile
        profile.verified_email_domain = True
        profile.save()
        self.assertTrue(profile.verified_email_domain)


class CategoryModelTest(TestCase):
    def test_category_creation(self):
        """Test category creation and string representation"""
        category = Category.objects.create(
            name='Electronics',
            icon='📱'
        )
        self.assertEqual(str(category), 'Electronics')
        self.assertEqual(category.icon, '📱')
    
    def test_category_slug_generation(self):
        """Test that slug is automatically generated"""
        category = Category.objects.create(
            name='Test Category',
            icon='🔧'
        )
        self.assertEqual(category.slug, 'test-category')


class TagModelTest(TestCase):
    def test_tag_creation(self):
        """Test tag creation"""
        tag = Tag.objects.create(name='blue')
        self.assertEqual(str(tag), 'blue')
    
    def test_tag_name_lowercase(self):
        """Test that tag names are stored in lowercase"""
        tag = Tag.objects.create(name='BLUE')
        self.assertEqual(tag.name, 'blue')


class ItemModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@college.edu',
            password='testpass123'
        )
        self.category = Category.objects.create(
            name='Electronics',
            icon='📱'
        )
    
    def test_item_creation(self):
        """Test item creation"""
        item = Item.objects.create(
            owner=self.user,
            type='LOST',
            title='Lost iPhone',
            description='Black iPhone 13 Pro',
            category=self.category
        )
        self.assertEqual(str(item), 'Lost iPhone')
        self.assertEqual(item.status, 'ACTIVE')
        self.assertTrue(item.slug)
    
    def test_item_qr_code_generation(self):
        """Test QR code generation on item save"""
        item = Item.objects.create(
            owner=self.user,
            type='FOUND',
            title='Found Wallet',
            description='Brown leather wallet',
            category=self.category
        )
        # QR code should be generated
        self.assertTrue(item.qr_code_image)
    
    def test_item_image_hash_generation(self):
        """Test image hash generation"""
        item = Item.objects.create(
            owner=self.user,
            type='LOST',
            title='Lost Keys',
            description='Car keys with blue keychain'
        )
        # Test that image hash field exists
        self.assertIsNotNone(item.image_hash)


class ClaimModelTest(TestCase):
    def setUp(self):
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
    
    def test_claim_creation(self):
        """Test claim creation"""
        claim = Claim.objects.create(
            item=self.item,
            claimer=self.claimer,
            answers_json={'explanation': 'This is my phone'}
        )
        self.assertEqual(claim.status, 'PENDING')
        self.assertEqual(str(claim), f"Claim by {self.claimer.username} for {self.item.title}")
    
    def test_unique_claim_per_user_per_item(self):
        """Test that users can only make one claim per item"""
        Claim.objects.create(
            item=self.item,
            claimer=self.claimer,
            answers_json={'explanation': 'This is my phone'}
        )
        
        # Attempting to create another claim should raise IntegrityError
        with self.assertRaises(IntegrityError):
            Claim.objects.create(
                item=self.item,
                claimer=self.claimer,
                answers_json={'explanation': 'Another claim'}
            )
    
    def test_claim_review_permission(self):
        """Test claim review permissions"""
        claim = Claim.objects.create(
            item=self.item,
            claimer=self.claimer,
            answers_json={'explanation': 'This is my phone'}
        )
        
        # Owner should be able to review
        self.assertTrue(claim.can_be_reviewed_by(self.owner))
        
        # Claimer should not be able to review
        self.assertFalse(claim.can_be_reviewed_by(self.claimer))
        
        # Moderator should be able to review
        moderator = User.objects.create_user(
            username='moderator',
            email='mod@college.edu',
            password='testpass123'
        )
        moderator.profile.role = 'moderator'
        moderator.profile.save()
        self.assertTrue(claim.can_be_reviewed_by(moderator))


class MessageModelTest(TestCase):
    def setUp(self):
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
        self.claim = Claim.objects.create(
            item=self.item,
            claimer=self.claimer,
            answers_json={'explanation': 'This is my phone'}
        )
    
    def test_message_creation(self):
        """Test message creation in claim thread"""
        message = Message.objects.create(
            claim=self.claim,
            sender=self.owner,
            content='Can you provide more details?'
        )
        self.assertEqual(message.sender, self.owner)
        self.assertEqual(message.claim, self.claim)
        self.assertFalse(message.is_system_message)


class NotificationModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@college.edu',
            password='testpass123'
        )
        self.item = Item.objects.create(
            owner=self.user,
            type='LOST',
            title='Lost Wallet',
            description='Black leather wallet'
        )
    
    def test_notification_creation(self):
        """Test notification creation"""
        notification = Notification.objects.create(
            user=self.user,
            type='claim',
            title='New claim submitted',
            message='Someone has claimed your item',
            related_item=self.item
        )
        self.assertFalse(notification.is_read)
        self.assertEqual(notification.user, self.user)
        self.assertEqual(str(notification), f"New claim submitted for {self.user.username}")


class ReportModelTest(TestCase):
    def setUp(self):
        self.reporter = User.objects.create_user(
            username='reporter',
            email='reporter@college.edu',
            password='testpass123'
        )
        self.reported_user = User.objects.create_user(
            username='reported',
            email='reported@college.edu',
            password='testpass123'
        )
        self.item = Item.objects.create(
            owner=self.reported_user,
            type='FOUND',
            title='Suspicious Item',
            description='This looks fake'
        )
    
    def test_report_creation(self):
        """Test report creation"""
        report = Report.objects.create(
            reporter=self.reporter,
            report_type='spam',
            reason='This item looks suspicious',
            reported_item=self.item
        )
        self.assertEqual(report.status, 'OPEN')
        self.assertEqual(report.reporter, self.reporter)
        self.assertEqual(report.reported_item, self.item)


class AuditLogModelTest(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@college.edu',
            password='testpass123'
        )
        self.item = Item.objects.create(
            owner=self.user,
            type='LOST',
            title='Lost Keys',
            description='Car keys with blue keychain'
        )
    
    def test_audit_log_creation(self):
        """Test audit log creation"""
        log = AuditLog.objects.create(
            item=self.item,
            action='created',
            details={'user': self.user.username}
        )
        self.assertEqual(log.item, self.item)
        self.assertEqual(log.action, 'created')
        self.assertIsNotNone(log.timestamp)
