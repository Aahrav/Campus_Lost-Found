import re
import hashlib
import os
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile
from django.conf import settings
from PIL import Image

try:
    import magic
    HAS_MAGIC = True
except ImportError:
    HAS_MAGIC = False


class SecurityValidator:
    """
    Security validation utilities for file uploads and content filtering.
    """
    
    # Profanity filter - basic word list (can be expanded)
    PROFANITY_WORDS = [
        'spam', 'scam', 'fake', 'fraud', 'cheat', 'steal', 'stolen',
        'illegal', 'drugs', 'weapon', 'bomb', 'violence'
    ]
    
    # Allowed file extensions
    ALLOWED_IMAGE_EXTENSIONS = ['.jpg', '.jpeg', '.png', '.gif', '.webp']
    ALLOWED_DOCUMENT_EXTENSIONS = ['.pdf', '.doc', '.docx', '.txt']
    
    # Maximum file sizes (in bytes)
    MAX_IMAGE_SIZE = 4 * 1024 * 1024  # 4MB
    MAX_DOCUMENT_SIZE = 10 * 1024 * 1024  # 10MB
    
    @classmethod
    def validate_text_content(cls, text, field_name="content"):
        """
        Validate text content for profanity and suspicious patterns.
        """
        if not text:
            return True
        
        text_lower = text.lower()
        errors = []
        
        # Check for profanity
        for word in cls.PROFANITY_WORDS:
            if word in text_lower:
                errors.append(f"Inappropriate content detected in {field_name}")
                break
        
        # Check for suspicious patterns
        if cls._has_suspicious_patterns(text):
            errors.append(f"Suspicious content patterns detected in {field_name}")
        
        # Check length limits
        if len(text) > 2000:
            errors.append(f"{field_name} is too long (maximum 2000 characters)")
        
        if errors:
            raise ValidationError(errors)
        
        return True
    
    @classmethod
    def _has_suspicious_patterns(cls, text):
        """
        Check for suspicious patterns like excessive URLs, phone numbers, etc.
        """
        # Check for excessive URLs
        url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
        urls = re.findall(url_pattern, text)
        if len(urls) > 2:
            return True
        
        # Check for phone number patterns
        phone_pattern = r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b'
        phones = re.findall(phone_pattern, text)
        if len(phones) > 1:
            return True
        
        # Check for email patterns
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        emails = re.findall(email_pattern, text)
        if len(emails) > 1:
            return True
        
        return False
    
    @classmethod
    def validate_uploaded_file(cls, uploaded_file: UploadedFile):
        """
        Validate uploaded files for security and format compliance.
        """
        if not uploaded_file:
            return True
        
        errors = []
        
        # Check file size
        if uploaded_file.size > cls.MAX_IMAGE_SIZE:
            errors.append(f"File size too large (maximum {cls.MAX_IMAGE_SIZE // (1024*1024)}MB)")
        
        # Check file extension
        file_ext = os.path.splitext(uploaded_file.name)[1].lower()
        allowed_extensions = cls.ALLOWED_IMAGE_EXTENSIONS + cls.ALLOWED_DOCUMENT_EXTENSIONS
        
        if file_ext not in allowed_extensions:
            errors.append(f"File type not allowed. Allowed types: {', '.join(allowed_extensions)}")
        
        # Validate file content matches extension
        try:
            if file_ext in cls.ALLOWED_IMAGE_EXTENSIONS:
                cls._validate_image_file(uploaded_file)
            elif file_ext in cls.ALLOWED_DOCUMENT_EXTENSIONS:
                cls._validate_document_file(uploaded_file)
        except Exception as e:
            errors.append(f"File validation failed: {str(e)}")
        
        if errors:
            raise ValidationError(errors)
        
        return True
    
    @classmethod
    def _validate_image_file(cls, uploaded_file):
        """
        Validate image files using PIL.
        """
        try:
            # Reset file pointer
            uploaded_file.seek(0)
            
            # Try to open with PIL
            with Image.open(uploaded_file) as img:
                # Verify it's a valid image
                img.verify()
                
                # Check dimensions (prevent extremely large images)
                if img.size[0] > 4000 or img.size[1] > 4000:
                    raise ValidationError("Image dimensions too large (maximum 4000x4000)")
                
                # Check for common image formats
                if img.format not in ['JPEG', 'PNG', 'GIF', 'WEBP']:
                    raise ValidationError(f"Unsupported image format: {img.format}")
            
            # Reset file pointer again
            uploaded_file.seek(0)
            
        except Exception as e:
            raise ValidationError(f"Invalid image file: {str(e)}")
    
    @classmethod
    def _validate_document_file(cls, uploaded_file):
        """
        Validate document files.
        """
        # Basic validation - check if file can be read
        try:
            uploaded_file.seek(0)
            content = uploaded_file.read(1024)  # Read first 1KB
            
            if not content:
                raise ValidationError("Empty document file")
            
            # Reset file pointer
            uploaded_file.seek(0)
            
        except Exception as e:
            raise ValidationError(f"Invalid document file: {str(e)}")
    
    @classmethod
    def sanitize_filename(cls, filename):
        """
        Sanitize filename to prevent directory traversal and other attacks.
        """
        if not filename:
            return 'unnamed_file'
        
        # Remove path components
        filename = os.path.basename(filename)
        
        # Remove or replace dangerous characters
        filename = re.sub(r'[^\w\s.-]', '', filename)
        filename = re.sub(r'[-\s]+', '-', filename)
        
        # Limit length
        name, ext = os.path.splitext(filename)
        if len(name) > 50:
            name = name[:50]
        
        return name + ext
    
    @classmethod
    def generate_secure_filename(cls, original_filename):
        """
        Generate a secure filename using hash.
        """
        timestamp = str(int(os.urandom(4).hex(), 16))
        name, ext = os.path.splitext(original_filename)
        
        # Create hash of original filename + timestamp
        hash_input = f"{name}_{timestamp}".encode('utf-8')
        file_hash = hashlib.md5(hash_input).hexdigest()[:12]
        
        return f"{file_hash}{ext}"
    
    @classmethod
    def validate_email_domain(cls, email):
        """
        Validate if email belongs to allowed educational domains.
        """
        if not email:
            return False
        
        # Extract domain
        domain = email.split('@')[-1].lower()
        
        # List of allowed educational domains (can be configured)
        allowed_domains = [
            'edu', 'ac.in', 'edu.in', 'university.edu', 'college.edu',
            'student.edu', 'gmail.com'  # For demo purposes
        ]
        
        # Check if domain ends with any allowed domain
        for allowed in allowed_domains:
            if domain.endswith(allowed):
                return True
        
        return False
    
    @classmethod
    def rate_limit_key(cls, user, action):
        """
        Generate rate limiting key for user actions.
        """
        return f"rate_limit:{user.id}:{action}"


class ContentModerator:
    """
    Content moderation utilities.
    """
    
    @classmethod
    def auto_moderate_item(cls, item):
        """
        Automatically moderate item content.
        """
        flags = []
        
        # Check title and description
        try:
            SecurityValidator.validate_text_content(item.title, "title")
        except ValidationError as e:
            flags.extend(e.messages)
        
        try:
            SecurityValidator.validate_text_content(item.description, "description")
        except ValidationError as e:
            flags.extend(e.messages)
        
        # Check for duplicate content
        from .duplicate_detection import duplicate_detector
        duplicates = duplicate_detector.find_duplicates(item)
        
        if duplicates and duplicates[0][1] > 0.95:  # Very high similarity
            flags.append("Potential duplicate content detected")
        
        return flags
    
    @classmethod
    def auto_moderate_claim(cls, claim):
        """
        Automatically moderate claim content.
        """
        flags = []
        
        # Check answers for suspicious content
        if hasattr(claim, 'answers_json') and claim.answers_json:
            for key, value in claim.answers_json.items():
                if isinstance(value, str):
                    try:
                        SecurityValidator.validate_text_content(value, f"answer_{key}")
                    except ValidationError as e:
                        flags.extend(e.messages)
        
        return flags


# Rate limiting decorator
def rate_limit(action, max_attempts=5, window_minutes=15):
    """
    Decorator for rate limiting user actions.
    Works with both function-based and class-based views.
    """
    def decorator(view_func):
        def wrapper(self_or_request, *args, **kwargs):
            # Determine if this is a class-based view method or function-based view
            if hasattr(self_or_request, 'request'):
                # Class-based view: first arg is self, request is an attribute
                request = self_or_request.request if hasattr(self_or_request, 'request') else args[0]
                # Call with self as first argument
                original_args = (self_or_request,) + args
            elif hasattr(self_or_request, 'user'):
                # Function-based view: first arg is request
                request = self_or_request
                original_args = (self_or_request,) + args
            else:
                # Class-based view method: first arg is self, second is request
                request = args[0] if args else None
                original_args = (self_or_request,) + args
            
            if not request or not hasattr(request, 'user') or not request.user.is_authenticated:
                return view_func(*original_args, **kwargs)
            
            from django.core.cache import cache
            
            key = SecurityValidator.rate_limit_key(request.user, action)
            current_attempts = cache.get(key, 0)
            
            if current_attempts >= max_attempts:
                from django.http import JsonResponse
                return JsonResponse({
                    'error': f'Rate limit exceeded. Try again in {window_minutes} minutes.'
                }, status=429)
            
            # Increment counter
            cache.set(key, current_attempts + 1, window_minutes * 60)
            
            return view_func(*original_args, **kwargs)
        
        return wrapper
    return decorator
