"""
Smart matching algorithm for Campus Lost & Found System
Provides explainable scoring for matching lost and found items
"""

import re
from difflib import SequenceMatcher
from datetime import datetime, timedelta
from django.db.models import Q
from items.models import Item
import math


class ItemMatcher:
    """
    Smart matching algorithm that scores potential matches between lost and found items
    """
    
    def __init__(self):
        self.stopwords = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 
            'of', 'with', 'by', 'is', 'was', 'are', 'were', 'be', 'been', 'have',
            'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could', 'should',
            'may', 'might', 'can', 'must', 'i', 'you', 'he', 'she', 'it', 'we',
            'they', 'me', 'him', 'her', 'us', 'them', 'my', 'your', 'his', 'her',
            'its', 'our', 'their', 'this', 'that', 'these', 'those'
        }
    
    def find_matches(self, item, limit=10):
        """
        Find potential matches for an item
        
        Args:
            item: Item instance to find matches for
            limit: Maximum number of matches to return
            
        Returns:
            List of dictionaries containing match information
        """
        # Get opposite type items (lost items match with found items and vice versa)
        opposite_type = 'FOUND' if item.type == 'LOST' else 'LOST'
        
        candidates = Item.objects.filter(
            type=opposite_type,
            status='OPEN'
        ).exclude(
            owner=item.owner  # Don't match with same user's items
        ).prefetch_related('tags', 'category', 'images')
        
        matches = []
        
        for candidate in candidates:
            score, breakdown = self.calculate_match_score(item, candidate)
            
            if score > 0.2:  # Only include matches with score > 20%
                matches.append({
                    'item': candidate,
                    'score': round(score * 100, 1),
                    'breakdown': breakdown,
                    'url': candidate.get_absolute_url(),
                    'title': candidate.title,
                    'description': candidate.description[:100] + '...' if len(candidate.description) > 100 else candidate.description,
                    'image_url': candidate.images.first().blurred_image.url if candidate.images.first() and candidate.images.first().blurred_image else (candidate.images.first().image.url if candidate.images.first() else None)
                })
        
        # Sort by score descending
        matches.sort(key=lambda x: x['score'], reverse=True)
        
        return matches[:limit]
    
    def calculate_match_score(self, item1, item2):
        """
        Calculate match score between two items
        
        Returns:
            tuple: (score, breakdown) where score is float 0-1 and breakdown is dict
        """
        breakdown = {}
        total_score = 0.0
        
        # 1. Title/Description Similarity (40% weight)
        title_similarity = self.text_similarity(item1.title, item2.title)
        desc_similarity = self.text_similarity(item1.description, item2.description)
        text_score = (title_similarity * 0.6 + desc_similarity * 0.4) * 0.4
        
        breakdown['text_similarity'] = {
            'score': round(text_score * 100, 1),
            'details': f"Title: {round(title_similarity * 100, 1)}%, Description: {round(desc_similarity * 100, 1)}%"
        }
        total_score += text_score
        
        # 2. Category Match (15% weight)
        category_score = 0.0
        if item1.category and item2.category:
            if item1.category == item2.category:
                category_score = 0.15
                breakdown['category_match'] = {
                    'score': 15.0,
                    'details': f"Both in '{item1.category.name}' category"
                }
            else:
                breakdown['category_match'] = {
                    'score': 0.0,
                    'details': f"Different categories: '{item1.category.name}' vs '{item2.category.name}'"
                }
        else:
            breakdown['category_match'] = {
                'score': 0.0,
                'details': "One or both items have no category"
            }
        total_score += category_score
        
        # 3. Tag Overlap (20% weight)
        tag_score = self.calculate_tag_overlap(item1, item2) * 0.2
        breakdown['tag_overlap'] = {
            'score': round(tag_score * 100, 1),
            'details': self.get_tag_overlap_details(item1, item2)
        }
        total_score += tag_score
        
        # 4. Date Proximity (15% weight)
        date_score = self.calculate_date_proximity(item1, item2) * 0.15
        breakdown['date_proximity'] = {
            'score': round(date_score * 100, 1),
            'details': self.get_date_proximity_details(item1, item2)
        }
        total_score += date_score
        
        # 5. Location Similarity (10% weight)
        location_score = self.calculate_location_similarity(item1, item2) * 0.1
        breakdown['location_similarity'] = {
            'score': round(location_score * 100, 1),
            'details': self.get_location_similarity_details(item1, item2)
        }
        total_score += location_score
        
        return min(total_score, 1.0), breakdown
    
    def text_similarity(self, text1, text2):
        """Calculate similarity between two text strings"""
        if not text1 or not text2:
            return 0.0
        
        # Normalize text
        text1 = self.normalize_text(text1)
        text2 = self.normalize_text(text2)
        
        # Use sequence matcher for basic similarity
        basic_similarity = SequenceMatcher(None, text1, text2).ratio()
        
        # Calculate token-based similarity
        tokens1 = set(self.tokenize(text1))
        tokens2 = set(self.tokenize(text2))
        
        if not tokens1 or not tokens2:
            return basic_similarity
        
        # Jaccard similarity
        intersection = len(tokens1.intersection(tokens2))
        union = len(tokens1.union(tokens2))
        jaccard_similarity = intersection / union if union > 0 else 0.0
        
        # Combine both similarities
        return (basic_similarity * 0.4 + jaccard_similarity * 0.6)
    
    def normalize_text(self, text):
        """Normalize text for comparison"""
        if not text:
            return ""
        
        # Convert to lowercase
        text = text.lower()
        
        # Remove special characters but keep spaces
        text = re.sub(r'[^\w\s]', ' ', text)
        
        # Remove extra whitespace
        text = ' '.join(text.split())
        
        return text
    
    def tokenize(self, text):
        """Tokenize text and remove stopwords"""
        if not text:
            return []
        
        tokens = text.split()
        # Remove stopwords and short tokens
        tokens = [token for token in tokens if token not in self.stopwords and len(token) > 2]
        
        return tokens
    
    def calculate_tag_overlap(self, item1, item2):
        """Calculate tag overlap score"""
        tags1 = set(tag.name.lower() for tag in item1.tags.all())
        tags2 = set(tag.name.lower() for tag in item2.tags.all())
        
        if not tags1 or not tags2:
            return 0.0
        
        intersection = len(tags1.intersection(tags2))
        union = len(tags1.union(tags2))
        
        return intersection / union if union > 0 else 0.0
    
    def get_tag_overlap_details(self, item1, item2):
        """Get details about tag overlap"""
        tags1 = set(tag.name.lower() for tag in item1.tags.all())
        tags2 = set(tag.name.lower() for tag in item2.tags.all())
        
        common_tags = tags1.intersection(tags2)
        
        if common_tags:
            return f"Common tags: {', '.join(common_tags)}"
        else:
            return "No common tags"
    
    def calculate_date_proximity(self, item1, item2):
        """Calculate date proximity score"""
        date1 = item1.get_date()
        date2 = item2.get_date()
        
        if not date1 or not date2:
            return 0.0
        
        # Calculate difference in days
        diff_days = abs((date1.date() - date2.date()).days)
        
        # Score decreases as days increase (max 30 days for any score)
        if diff_days == 0:
            return 1.0
        elif diff_days <= 7:
            return 1.0 - (diff_days / 7) * 0.3  # 70-100% for within a week
        elif diff_days <= 30:
            return 0.7 - ((diff_days - 7) / 23) * 0.7  # 0-70% for 1-4 weeks
        else:
            return 0.0
    
    def get_date_proximity_details(self, item1, item2):
        """Get details about date proximity"""
        date1 = item1.get_date()
        date2 = item2.get_date()
        
        if not date1 or not date2:
            return "One or both items have no date"
        
        diff_days = abs((date1.date() - date2.date()).days)
        
        if diff_days == 0:
            return "Same day"
        elif diff_days == 1:
            return "1 day apart"
        elif diff_days <= 7:
            return f"{diff_days} days apart"
        elif diff_days <= 30:
            return f"{diff_days} days apart ({diff_days // 7} weeks)"
        else:
            return f"{diff_days} days apart (over a month)"
    
    def calculate_location_similarity(self, item1, item2):
        """Calculate location similarity score"""
        loc1 = item1.get_location_text()
        loc2 = item2.get_location_text()
        
        if not loc1 or not loc2:
            return 0.0
        
        # Simple text similarity for locations
        return self.text_similarity(loc1, loc2)
    
    def get_location_similarity_details(self, item1, item2):
        """Get details about location similarity"""
        loc1 = item1.get_location_text()
        loc2 = item2.get_location_text()
        
        if not loc1 or not loc2:
            return "One or both items have no location"
        
        similarity = self.text_similarity(loc1, loc2)
        
        if similarity > 0.8:
            return f"Very similar locations: '{loc1}' and '{loc2}'"
        elif similarity > 0.5:
            return f"Similar locations: '{loc1}' and '{loc2}'"
        elif similarity > 0.2:
            return f"Somewhat similar locations: '{loc1}' and '{loc2}'"
        else:
            return f"Different locations: '{loc1}' and '{loc2}'"


# Global matcher instance
matcher = ItemMatcher()
