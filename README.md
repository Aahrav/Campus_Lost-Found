# Campus Lost & Found System

A comprehensive Django web application for managing lost and found items on campus with smart matching, claim verification, and moderation features.

## Features

### Core Functionality
- **Item Management**: Report lost or found items with detailed descriptions, images, and metadata
- **Smart Matching**: AI-powered matching algorithm that finds potential matches based on text similarity, categories, tags, dates, and locations
- **Claim System**: Secure claim process with ownership verification questions and proof uploads
- **Messaging**: In-app messaging system for communication between item owners and claimers
- **Notifications**: Real-time notifications for claims, matches, and system updates

### Unique Features
- **QR Code Generation**: Automatic QR code generation for each item for easy sharing
- **Privacy Blur Tool**: Canvas-based image editing to blur sensitive information before upload
- **Duplicate Detection**: Perceptual image hashing and text similarity to identify potential duplicates
- **Trust Scores**: User reputation system based on successful claims and community feedback
- **Explainable Matching**: Detailed breakdown of why items are matched with scoring explanations

### Security & Moderation
- **Content Moderation**: Automated detection of inappropriate content, spam, and suspicious patterns
- **File Upload Security**: Comprehensive validation for image uploads with size and type restrictions
- **Rate Limiting**: Protection against abuse with configurable rate limits
- **Moderation Queue**: Admin interface for reviewing flagged content and managing reports
- **Audit Logging**: Complete audit trail of all system actions

### Administrative Features
- **Bulk Operations**: Bulk approve/reject items and claims, bulk upload via CSV
- **Export Functionality**: Export data in CSV and JSON formats
- **Advanced Filtering**: Filter items by status, type, category, date ranges
- **Statistics Dashboard**: Overview of system usage and moderation metrics

## Technology Stack

- **Backend**: Django 4.2+, Python 3.10+
- **Database**: SQLite (development), PostgreSQL (production ready)
- **Frontend**: HTML5, CSS3, JavaScript (ES6+), Bootstrap 5
- **Image Processing**: Pillow for image manipulation and perceptual hashing
- **QR Codes**: qrcode library for QR code generation
- **Security**: Django's built-in security features + custom validation

## Installation & Setup

### Prerequisites
- Python 3.10 or higher
- pip (Python package installer)
- Git

### Quick Start

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd campus_lnf
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   
   # On Windows
   venv\Scripts\activate
   
   # On macOS/Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up the database**
   ```bash
   python manage.py makemigrations
   python manage.py migrate
   ```

5. **Create a superuser**
   ```bash
   python manage.py createsuperuser
   ```

6. **Load sample data (optional)**
   ```bash
   python manage.py loaddata fixtures/sample_data.json
   ```

7. **Run the development server**
   ```bash
   python manage.py runserver
   ```

8. **Access the application**
   - Main site: http://127.0.0.1:8000/
   - Admin panel: http://127.0.0.1:8000/admin/

### Environment Configuration

Create a `.env` file in the project root for environment-specific settings:

```env
DEBUG=True
SECRET_KEY=your-secret-key-here
ALLOWED_HOSTS=localhost,127.0.0.1
DATABASE_URL=sqlite:///db.sqlite3

# Email settings (optional)
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_USE_TLS=True
EMAIL_HOST_USER=your-email@gmail.com
EMAIL_HOST_PASSWORD=your-app-password

# File upload settings
MAX_UPLOAD_SIZE=5242880  # 5MB
ALLOWED_IMAGE_TYPES=jpg,jpeg,png,gif,webp
```

## Usage Guide

### For Students

1. **Register an Account**
   - Use your institutional email address
   - Complete your profile with contact information

2. **Report a Lost Item**
   - Go to "Report Lost Item"
   - Fill in detailed description, location, and date
   - Upload clear photos (use privacy blur for sensitive info)
   - Add relevant tags for better matching

3. **Report a Found Item**
   - Go to "Report Found Item"
   - Provide description and location where found
   - Upload photos of the item
   - The system will automatically suggest potential matches

4. **Claim an Item**
   - Browse found items or check your match notifications
   - Click "Claim This Item" on matching items
   - Answer ownership verification questions
   - Upload proof of ownership if requested
   - Wait for owner or moderator approval

5. **Manage Your Items**
   - View all your items in the dashboard
   - Track claim status and messages
   - Respond to ownership verification requests
   - Mark items as recovered when returned

### For Moderators

1. **Access Moderation Queue**
   - Log in with moderator account
   - Go to "Moderation" in the admin menu

2. **Review Flagged Content**
   - Check items flagged by the auto-moderation system
   - Review reports from users
   - Approve or reject items and claims

3. **Bulk Operations**
   - Use bulk actions for efficient moderation
   - Export data for analysis
   - Upload items in bulk via CSV

4. **Monitor System Health**
   - Check statistics dashboard
   - Review audit logs
   - Monitor user trust scores

## API Documentation

The system provides RESTful APIs for integration and mobile app development:

### Authentication
All API endpoints require authentication. Include the session cookie or use Django's token authentication.

### Endpoints

#### Items
- `GET /api/items/` - List all items with filtering
- `GET /api/items/{id}/` - Get item details
- `GET /api/items/{id}/matches/` - Get potential matches for an item
- `POST /api/items/{id}/duplicate-check/` - Check for duplicates

#### Claims
- `GET /api/claims/` - List user's claims
- `POST /api/claims/` - Create a new claim
- `PUT /api/claims/{id}/decision/` - Approve/reject a claim

#### Notifications
- `GET /api/notifications/` - Get user notifications
- `PUT /api/notifications/{id}/read/` - Mark notification as read

#### Categories and Tags
- `GET /api/categories/` - List all categories
- `GET /api/tags/` - List all tags

### Example API Usage

```javascript
// Get potential matches for an item
fetch('/api/items/123/matches/', {
    method: 'GET',
    headers: {
        'X-CSRFToken': getCookie('csrftoken'),
        'Content-Type': 'application/json'
    }
})
.then(response => response.json())
.then(data => {
    console.log('Matches:', data.matches);
});

// Create a new claim
fetch('/api/claims/', {
    method: 'POST',
    headers: {
        'X-CSRFToken': getCookie('csrftoken'),
        'Content-Type': 'application/json'
    },
    body: JSON.stringify({
        item: 123,
        explanation: 'This is my lost phone...',
        answers: {
            'question_1': 'Blue case',
            'question_2': 'Cracked screen'
        }
    })
})
.then(response => response.json())
.then(data => {
    console.log('Claim created:', data);
});
```

## Testing

Run the comprehensive test suite:

```bash
# Run all tests
python manage.py test

# Run specific test modules
python manage.py test tests.test_models
python manage.py test tests.test_views
python manage.py test tests.test_security
python manage.py test tests.test_matching

# Run tests with coverage
pip install coverage
coverage run --source='.' manage.py test
coverage report
coverage html  # Generate HTML coverage report
```

### Test Coverage
The test suite covers:
- Model functionality and relationships
- View logic and permissions
- API endpoints and responses
- Security validations
- Matching algorithm accuracy
- File upload security
- Authentication and authorization

## Deployment

### Production Settings

1. **Environment Variables**
   ```env
   DEBUG=False
   SECRET_KEY=your-production-secret-key
   ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
   DATABASE_URL=postgresql://user:password@host:port/dbname
   ```

2. **Database Migration**
   ```bash
   python manage.py migrate --settings=campus_lnf.settings.production
   ```

3. **Static Files**
   ```bash
   python manage.py collectstatic --settings=campus_lnf.settings.production
   ```

4. **Security Checklist**
   ```bash
   python manage.py check --deploy
   ```

### Docker Deployment

```dockerfile
FROM python:3.10-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
RUN python manage.py collectstatic --noinput

EXPOSE 8000
CMD ["gunicorn", "campus_lnf.wsgi:application", "--bind", "0.0.0.0:8000"]
```

## Configuration

### Matching Algorithm Tuning

Adjust matching weights in `common/matching.py`:

```python
# Matching component weights (must sum to 1.0)
WEIGHTS = {
    'text_similarity': 0.4,    # Title/description similarity
    'category_match': 0.15,    # Same category bonus
    'tag_overlap': 0.2,        # Common tags
    'date_proximity': 0.15,    # Date closeness
    'location_similarity': 0.1  # Location similarity
}
```

### Security Settings

Configure security parameters in `common/security.py`:

```python
# Content validation settings
MAX_TEXT_LENGTH = 2000
PROFANITY_THRESHOLD = 0.8
SUSPICIOUS_PATTERN_THRESHOLD = 3

# File upload limits
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB
ALLOWED_EXTENSIONS = ['jpg', 'jpeg', 'png', 'gif', 'webp', 'pdf']

# Rate limiting
RATE_LIMITS = {
    'item_create': {'max_attempts': 5, 'window_minutes': 60},
    'claim_create': {'max_attempts': 10, 'window_minutes': 60},
    'message_send': {'max_attempts': 20, 'window_minutes': 60}
}
```

## Troubleshooting

### Common Issues

1. **Database Migration Errors**
   ```bash
   # Reset migrations (development only)
   python manage.py migrate --fake-initial
   
   # Or delete migration files and recreate
   find . -path "*/migrations/*.py" -not -name "__init__.py" -delete
   python manage.py makemigrations
   python manage.py migrate
   ```

2. **Static Files Not Loading**
   ```bash
   python manage.py collectstatic --clear
   python manage.py collectstatic
   ```

3. **Permission Errors**
   ```bash
   # Check file permissions
   chmod -R 755 media/
   chmod -R 755 static/
   ```

4. **Memory Issues with Large Images**
   - Reduce MAX_FILE_SIZE in settings
   - Implement image compression
   - Use cloud storage for large files

### Debug Mode

Enable debug logging in `settings.py`:

```python
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'handlers': {
        'file': {
            'level': 'DEBUG',
            'class': 'logging.FileHandler',
            'filename': 'debug.log',
        },
    },
    'loggers': {
        'django': {
            'handlers': ['file'],
            'level': 'DEBUG',
            'propagate': True,
        },
    },
}
```

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Make your changes
4. Add tests for new functionality
5. Run the test suite (`python manage.py test`)
6. Commit your changes (`git commit -m 'Add amazing feature'`)
7. Push to the branch (`git push origin feature/amazing-feature`)
8. Open a Pull Request

### Code Style
- Follow PEP 8 for Python code
- Use meaningful variable and function names
- Add docstrings for all functions and classes
- Write tests for new features
- Update documentation as needed

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

For support and questions:
- Create an issue on GitHub
- Contact the development team
- Check the documentation wiki

## Acknowledgments

- Django community for the excellent framework
- Bootstrap for the responsive UI components
- Pillow library for image processing capabilities
- All contributors and testers

---

**Campus Lost & Found System** - Helping reunite people with their belongings through smart technology and community collaboration.
