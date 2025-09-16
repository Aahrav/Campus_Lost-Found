from django.test import TestCase
from django.contrib.auth.models import User
from items.models import Item, Category, Tag
from common.matching import ItemMatcher
from datetime import datetime, timedelta
from django.utils import timezone


class ItemMatcherTest(TestCase):
    def setUp(self):
        self.matcher = ItemMatcher()
        
        # Create test users
        self.user1 = User.objects.create_user(
            username='user1',
            email='user1@college.edu',
            password='testpass123'
        )
        self.user2 = User.objects.create_user(
            username='user2',
            email='user2@college.edu',
            password='testpass123'
        )
        
        # Create test category
        self.electronics = Category.objects.create(
            name='Electronics',
            icon='📱'
        )
        
        # Create test tags
        self.blue_tag = Tag.objects.create(name='blue')
        self.iphone_tag = Tag.objects.create(name='iphone')
        self.case_tag = Tag.objects.create(name='case')
    
    def test_text_similarity_identical(self):
        """Test text similarity with identical strings"""
        similarity = self.matcher.text_similarity("iPhone 13 Pro", "iPhone 13 Pro")
        self.assertEqual(similarity, 1.0)
    
    def test_text_similarity_different(self):
        """Test text similarity with completely different strings"""
        similarity = self.matcher.text_similarity("iPhone", "Wallet")
        self.assertLess(similarity, 0.3)
    
    def test_text_similarity_partial(self):
        """Test text similarity with partially matching strings"""
        similarity = self.matcher.text_similarity("iPhone 13 Pro Max", "iPhone 13 Pro")
        self.assertGreater(similarity, 0.7)
    
    def test_calculate_tag_overlap_identical(self):
        """Test tag overlap calculation with identical tags"""
        item1 = Item.objects.create(
            owner=self.user1,
            type='LOST',
            title='Lost iPhone',
            description='Blue iPhone with case'
        )
        item2 = Item.objects.create(
            owner=self.user2,
            type='FOUND',
            title='Found Phone',
            description='iPhone found in library'
        )
        
        # Add same tags to both items
        item1.tags.add(self.blue_tag, self.iphone_tag)
        item2.tags.add(self.blue_tag, self.iphone_tag)
        
        overlap = self.matcher.calculate_tag_overlap(item1, item2)
        self.assertEqual(overlap, 1.0)
    
    def test_calculate_tag_overlap_partial(self):
        """Test tag overlap calculation with partial overlap"""
        item1 = Item.objects.create(
            owner=self.user1,
            type='LOST',
            title='Lost iPhone',
            description='Blue iPhone with case'
        )
        item2 = Item.objects.create(
            owner=self.user2,
            type='FOUND',
            title='Found Phone',
            description='iPhone found in library'
        )
        
        # Add different tags
        item1.tags.add(self.blue_tag, self.iphone_tag, self.case_tag)
        item2.tags.add(self.iphone_tag)
        
        overlap = self.matcher.calculate_tag_overlap(item1, item2)
        expected = 1.0 / 3.0  # 1 common tag out of 3 total unique tags
        self.assertAlmostEqual(overlap, expected, places=2)
    
    def test_calculate_tag_overlap_none(self):
        """Test tag overlap calculation with no overlap"""
        item1 = Item.objects.create(
            owner=self.user1,
            type='LOST',
            title='Lost iPhone',
            description='Blue iPhone'
        )
        item2 = Item.objects.create(
            owner=self.user2,
            type='FOUND',
            title='Found Wallet',
            description='Brown wallet'
        )
        
        # Add different tags
        item1.tags.add(self.blue_tag, self.iphone_tag)
        item2.tags.add(self.case_tag)
        
        overlap = self.matcher.calculate_tag_overlap(item1, item2)
        self.assertEqual(overlap, 0.0)
    
    def test_calculate_date_proximity_same_day(self):
        """Test date proximity calculation for same day"""
        now = timezone.now()
        
        item1 = Item.objects.create(
            owner=self.user1,
            type='LOST',
            title='Lost iPhone',
            description='Blue iPhone',
            date_lost_found=now
        )
        item2 = Item.objects.create(
            owner=self.user2,
            type='FOUND',
            title='Found Phone',
            description='iPhone found',
            date_lost_found=now
        )
        
        proximity = self.matcher.calculate_date_proximity(item1, item2)
        self.assertEqual(proximity, 1.0)
    
    def test_calculate_date_proximity_one_day_apart(self):
        """Test date proximity calculation for items one day apart"""
        now = timezone.now()
        yesterday = now - timedelta(days=1)
        
        item1 = Item.objects.create(
            owner=self.user1,
            type='LOST',
            title='Lost iPhone',
            description='Blue iPhone',
            date_lost_found=now
        )
        item2 = Item.objects.create(
            owner=self.user2,
            type='FOUND',
            title='Found Phone',
            description='iPhone found',
            date_lost_found=yesterday
        )
        
        proximity = self.matcher.calculate_date_proximity(item1, item2)
        self.assertGreater(proximity, 0.8)
    
    def test_calculate_date_proximity_far_apart(self):
        """Test date proximity calculation for items far apart"""
        now = timezone.now()
        month_ago = now - timedelta(days=30)
        
        item1 = Item.objects.create(
            owner=self.user1,
            type='LOST',
            title='Lost iPhone',
            description='Blue iPhone',
            date_lost_found=now
        )
        item2 = Item.objects.create(
            owner=self.user2,
            type='FOUND',
            title='Found Phone',
            description='iPhone found',
            date_lost_found=month_ago
        )
        
        proximity = self.matcher.calculate_date_proximity(item1, item2)
        self.assertLess(proximity, 0.1)
    
    def test_calculate_location_similarity_exact(self):
        """Test location similarity with exact match"""
        item1 = Item.objects.create(
            owner=self.user1,
            type='LOST',
            title='Lost iPhone',
            description='Blue iPhone',
            location='Library Building, 2nd Floor'
        )
        item2 = Item.objects.create(
            owner=self.user2,
            type='FOUND',
            title='Found Phone',
            description='iPhone found',
            location='Library Building, 2nd Floor'
        )
        
        similarity = self.matcher.calculate_location_similarity(item1, item2)
        self.assertEqual(similarity, 1.0)
    
    def test_calculate_location_similarity_partial(self):
        """Test location similarity with partial match"""
        item1 = Item.objects.create(
            owner=self.user1,
            type='LOST',
            title='Lost iPhone',
            description='Blue iPhone',
            location='Library Building, 2nd Floor'
        )
        item2 = Item.objects.create(
            owner=self.user2,
            type='FOUND',
            title='Found Phone',
            description='iPhone found',
            location='Library Building, 1st Floor'
        )
        
        similarity = self.matcher.calculate_location_similarity(item1, item2)
        self.assertGreater(similarity, 0.5)
        self.assertLess(similarity, 1.0)
    
    def test_calculate_match_score_perfect_match(self):
        """Test match score calculation for perfect match"""
        item1 = Item.objects.create(
            owner=self.user1,
            type='LOST',
            title='iPhone 13 Pro',
            description='Blue iPhone 13 Pro with case',
            category=self.electronics,
            location='Library Building',
            date_lost_found=timezone.now()
        )
        item2 = Item.objects.create(
            owner=self.user2,
            type='FOUND',
            title='iPhone 13 Pro',
            description='Blue iPhone 13 Pro with case',
            category=self.electronics,
            location='Library Building',
            date_lost_found=timezone.now()
        )
        
        # Add same tags
        item1.tags.add(self.blue_tag, self.iphone_tag)
        item2.tags.add(self.blue_tag, self.iphone_tag)
        
        score, breakdown = self.matcher.calculate_match_score(item1, item2)
        self.assertGreater(score, 0.9)
        
        # Check breakdown structure
        self.assertIn('text_similarity', breakdown)
        self.assertIn('category_match', breakdown)
        self.assertIn('tag_overlap', breakdown)
        self.assertIn('date_proximity', breakdown)
        self.assertIn('location_similarity', breakdown)
    
    def test_calculate_match_score_no_match(self):
        """Test match score calculation for no match"""
        item1 = Item.objects.create(
            owner=self.user1,
            type='LOST',
            title='iPhone',
            description='Lost my phone',
            location='Library'
        )
        item2 = Item.objects.create(
            owner=self.user2,
            type='FOUND',
            title='Wallet',
            description='Found a wallet',
            location='Cafeteria'
        )
        
        score, breakdown = self.matcher.calculate_match_score(item1, item2)
        self.assertLess(score, 0.3)
    
    def test_find_matches_for_item(self):
        """Test finding matches for a specific item"""
        # Create a lost item
        lost_item = Item.objects.create(
            owner=self.user1,
            type='LOST',
            title='Lost iPhone',
            description='Blue iPhone 13 Pro',
            category=self.electronics
        )
        
        # Create potential matches
        found_item1 = Item.objects.create(
            owner=self.user2,
            type='FOUND',
            title='Found iPhone',
            description='Blue iPhone 13 Pro found in library',
            category=self.electronics,
            status='OPEN'
        )
        
        found_item2 = Item.objects.create(
            owner=self.user2,
            type='FOUND',
            title='Found Wallet',
            description='Brown leather wallet',
            status='OPEN'
        )
        
        matches = self.matcher.find_matches_for_item(lost_item)
        
        # Should find the iPhone but not the wallet
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]['item'].id, found_item1.id)
        self.assertGreater(matches[0]['score'], 0.5)
    
    def test_find_matches_excludes_same_owner(self):
        """Test that matches exclude items from same owner"""
        # Create items from same owner
        item1 = Item.objects.create(
            owner=self.user1,
            type='LOST',
            title='Lost iPhone',
            description='Blue iPhone'
        )
        
        item2 = Item.objects.create(
            owner=self.user1,  # Same owner
            type='FOUND',
            title='Found iPhone',
            description='Blue iPhone found'
        )
        
        matches = self.matcher.find_matches_for_item(item1)
        self.assertEqual(len(matches), 0)
    
    def test_find_matches_excludes_closed_items(self):
        """Test that matches exclude closed items"""
        lost_item = Item.objects.create(
            owner=self.user1,
            type='LOST',
            title='Lost iPhone',
            description='Blue iPhone'
        )
        
        closed_item = Item.objects.create(
            owner=self.user2,
            type='FOUND',
            title='Found iPhone',
            description='Blue iPhone',
            status='CLOSED'  # Closed item
        )
        
        matches = self.matcher.find_matches_for_item(lost_item)
        self.assertEqual(len(matches), 0)
    
    def test_match_score_components_weights(self):
        """Test that match score components have correct weights"""
        item1 = Item.objects.create(
            owner=self.user1,
            type='LOST',
            title='Test Item',
            description='Test description'
        )
        item2 = Item.objects.create(
            owner=self.user2,
            type='FOUND',
            title='Test Item',
            description='Test description'
        )
        
        score, breakdown = self.matcher.calculate_match_score(item1, item2)
        
        # Text similarity should be the highest component (40% weight)
        text_score = breakdown['text_similarity']['score']
        self.assertGreater(text_score, 30)  # Should be close to 40% of 100
    
    def test_get_tag_overlap_details(self):
        """Test tag overlap details generation"""
        item1 = Item.objects.create(
            owner=self.user1,
            type='LOST',
            title='Lost iPhone',
            description='Blue iPhone'
        )
        item2 = Item.objects.create(
            owner=self.user2,
            type='FOUND',
            title='Found Phone',
            description='iPhone found'
        )
        
        item1.tags.add(self.blue_tag, self.iphone_tag)
        item2.tags.add(self.iphone_tag)
        
        details = self.matcher.get_tag_overlap_details(item1, item2)
        self.assertIn('iphone', details.lower())
        self.assertIn('common', details.lower())
    
    def test_get_date_proximity_details(self):
        """Test date proximity details generation"""
        now = timezone.now()
        yesterday = now - timedelta(days=1)
        
        item1 = Item.objects.create(
            owner=self.user1,
            type='LOST',
            title='Lost iPhone',
            description='Blue iPhone',
            date_lost_found=now
        )
        item2 = Item.objects.create(
            owner=self.user2,
            type='FOUND',
            title='Found Phone',
            description='iPhone found',
            date_lost_found=yesterday
        )
        
        details = self.matcher.get_date_proximity_details(item1, item2)
        self.assertIn('day', details.lower())
    
    def test_get_location_similarity_details(self):
        """Test location similarity details generation"""
        item1 = Item.objects.create(
            owner=self.user1,
            type='LOST',
            title='Lost iPhone',
            description='Blue iPhone',
            location='Library Building'
        )
        item2 = Item.objects.create(
            owner=self.user2,
            type='FOUND',
            title='Found Phone',
            description='iPhone found',
            location='Library Building'
        )
        
        details = self.matcher.get_location_similarity_details(item1, item2)
        self.assertIn('library', details.lower())
