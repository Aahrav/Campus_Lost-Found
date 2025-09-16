import hashlib
import os
from PIL import Image
from django.core.files.storage import default_storage
from django.conf import settings
from items.models import Item, ItemImage

try:
    import imagehash
    HAS_IMAGEHASH = True
except ImportError:
    HAS_IMAGEHASH = False


class DuplicateDetector:
    """
    Detects duplicate items based on image similarity and text content.
    """
    
    def __init__(self):
        self.similarity_threshold = 0.85  # Threshold for considering items as duplicates
        self.image_hash_threshold = 10    # Hamming distance threshold for image hashes
    
    def find_duplicates(self, item):
        """
        Find potential duplicate items for a given item.
        Returns a list of (item, similarity_score) tuples.
        """
        duplicates = []
        
        # Get all items of the same type (lost/found) excluding the current item
        similar_items = Item.objects.filter(
            type=item.type,
            status='ACTIVE'
        ).exclude(id=item.id)
        
        # If item has category, prioritize items in the same category
        if item.category:
            similar_items = similar_items.filter(category=item.category)
        
        for similar_item in similar_items:
            similarity_score = self.calculate_similarity(item, similar_item)
            
            if similarity_score >= self.similarity_threshold:
                duplicates.append((similar_item, similarity_score))
        
        # Sort by similarity score (highest first)
        duplicates.sort(key=lambda x: x[1], reverse=True)
        
        return duplicates[:5]  # Return top 5 duplicates
    
    def calculate_similarity(self, item1, item2):
        """
        Calculate overall similarity between two items.
        """
        # Text similarity (40% weight)
        text_similarity = self.calculate_text_similarity(item1, item2)
        
        # Image similarity (40% weight)
        image_similarity = self.calculate_image_similarity(item1, item2)
        
        # Metadata similarity (20% weight)
        metadata_similarity = self.calculate_metadata_similarity(item1, item2)
        
        # Weighted average
        overall_similarity = (
            text_similarity * 0.4 +
            image_similarity * 0.4 +
            metadata_similarity * 0.2
        )
        
        return overall_similarity
    
    def calculate_text_similarity(self, item1, item2):
        """
        Calculate text similarity between titles and descriptions.
        """
        from difflib import SequenceMatcher
        
        # Title similarity
        title_similarity = SequenceMatcher(
            None, 
            item1.title.lower(), 
            item2.title.lower()
        ).ratio()
        
        # Description similarity
        desc_similarity = SequenceMatcher(
            None, 
            item1.description.lower(), 
            item2.description.lower()
        ).ratio()
        
        # Weighted average (title is more important)
        return title_similarity * 0.7 + desc_similarity * 0.3
    
    def calculate_image_similarity(self, item1, item2):
        """
        Calculate image similarity using perceptual hashing.
        """
        try:
            # Get primary images for both items
            image1 = item1.images.first()
            image2 = item2.images.first()
            
            if not image1 or not image2:
                return 0.0
            
            # Calculate perceptual hashes
            hash1 = self.get_image_hash(image1.image.path)
            hash2 = self.get_image_hash(image2.image.path)
            
            if hash1 and hash2:
                if HAS_IMAGEHASH:
                    # Use imagehash library's built-in comparison
                    try:
                        import imagehash
                        hash_obj1 = imagehash.hex_to_hash(hash1)
                        hash_obj2 = imagehash.hex_to_hash(hash2)
                        hamming_distance = hash_obj1 - hash_obj2
                        max_distance = len(hash1) * 4  # Each hex char represents 4 bits
                        similarity = 1 - (hamming_distance / max_distance)
                        return max(0, similarity)
                    except:
                        # Fallback to manual calculation
                        pass
                
                # Manual Hamming distance calculation
                try:
                    hamming_distance = bin(int(hash1, 16) ^ int(hash2, 16)).count('1')
                    max_distance = len(hash1) * 4  # Each hex char represents 4 bits
                    similarity = 1 - (hamming_distance / max_distance)
                    return max(0, similarity)
                except:
                    return 0.0
            
        except Exception as e:
            print(f"Error calculating image similarity: {e}")
        
        return 0.0
    
    def get_image_hash(self, image_path):
        """
        Generate perceptual hash for an image.
        """
        try:
            with Image.open(image_path) as img:
                if HAS_IMAGEHASH:
                    # Use imagehash library for better perceptual hashing
                    hash_obj = imagehash.average_hash(img)
                    return str(hash_obj)
                else:
                    # Fallback: simple average hash implementation
                    img = img.convert('L').resize((8, 8), Image.Resampling.LANCZOS)
                    
                    # Calculate average pixel value
                    pixels = list(img.getdata())
                    avg = sum(pixels) / len(pixels)
                    
                    # Generate hash based on pixel comparison to average
                    hash_bits = []
                    for pixel in pixels:
                        hash_bits.append('1' if pixel > avg else '0')
                    
                    # Convert to hexadecimal
                    hash_string = ''.join(hash_bits)
                    return hex(int(hash_string, 2))[2:]
                
        except Exception as e:
            print(f"Error generating image hash: {e}")
            return None
    
    def calculate_metadata_similarity(self, item1, item2):
        """
        Calculate similarity based on metadata (tags, location, dates).
        """
        similarity_score = 0.0
        factors = 0
        
        # Tag similarity
        tags1 = set(item1.tags.values_list('name', flat=True))
        tags2 = set(item2.tags.values_list('name', flat=True))
        
        if tags1 or tags2:
            if tags1 and tags2:
                intersection = len(tags1.intersection(tags2))
                union = len(tags1.union(tags2))
                tag_similarity = intersection / union if union > 0 else 0
            else:
                tag_similarity = 0
            
            similarity_score += tag_similarity
            factors += 1
        
        # Location similarity (basic text comparison)
        location1 = (item1.last_seen_location_text or item1.found_location_text or '').lower()
        location2 = (item2.last_seen_location_text or item2.found_location_text or '').lower()
        
        if location1 and location2:
            from difflib import SequenceMatcher
            location_similarity = SequenceMatcher(None, location1, location2).ratio()
            similarity_score += location_similarity
            factors += 1
        
        # Date proximity (for lost/found items)
        if item1.type == 'LOST' and item2.type == 'LOST':
            date1 = item1.date_lost
            date2 = item2.date_lost
        elif item1.type == 'FOUND' and item2.type == 'FOUND':
            date1 = item1.date_found
            date2 = item2.date_found
        else:
            date1 = date2 = None
        
        if date1 and date2:
            # Calculate days difference
            days_diff = abs((date1 - date2).days)
            # Similarity decreases as days difference increases
            date_similarity = max(0, 1 - (days_diff / 30))  # 30 days = 0 similarity
            similarity_score += date_similarity
            factors += 1
        
        return similarity_score / factors if factors > 0 else 0.0
    
    def mark_as_duplicate(self, item1, item2, confidence_score):
        """
        Mark items as potential duplicates in the database.
        """
        # This could be implemented with a separate DuplicateReport model
        # For now, we'll add it to the audit log
        from items.models import AuditLog
        
        AuditLog.objects.create(
            item=item1,
            action='duplicate_detected',
            details={
                'duplicate_item_id': item2.id,
                'confidence_score': confidence_score,
                'detection_method': 'automatic'
            }
        )
    
    def get_duplicate_report(self, item):
        """
        Generate a detailed duplicate detection report.
        """
        duplicates = self.find_duplicates(item)
        
        report = {
            'item_id': item.id,
            'item_title': item.title,
            'duplicates_found': len(duplicates),
            'duplicates': []
        }
        
        for duplicate_item, similarity_score in duplicates:
            duplicate_info = {
                'id': duplicate_item.id,
                'title': duplicate_item.title,
                'similarity_score': round(similarity_score, 3),
                'owner': duplicate_item.owner.username,
                'created_at': duplicate_item.created_at.isoformat(),
                'url': f'/items/{duplicate_item.id}/'
            }
            
            # Add detailed similarity breakdown
            text_sim = self.calculate_text_similarity(item, duplicate_item)
            image_sim = self.calculate_image_similarity(item, duplicate_item)
            meta_sim = self.calculate_metadata_similarity(item, duplicate_item)
            
            duplicate_info['similarity_breakdown'] = {
                'text_similarity': round(text_sim, 3),
                'image_similarity': round(image_sim, 3),
                'metadata_similarity': round(meta_sim, 3)
            }
            
            report['duplicates'].append(duplicate_info)
        
        return report


# Global instance
duplicate_detector = DuplicateDetector()
