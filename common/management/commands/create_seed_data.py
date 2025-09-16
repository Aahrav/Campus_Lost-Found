from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import datetime, timedelta
import random

from accounts.models import Profile
from items.models import Category, Tag, Item
from claims.models import OwnershipQuestion
from notifications.models import Notification


class Command(BaseCommand):
    help = 'Create seed data for Campus Lost & Found System'

    def handle(self, *args, **options):
        self.stdout.write('Creating seed data...')
        
        # Create categories
        self.create_categories()
        
        # Create tags
        self.create_tags()
        
        # Create users
        self.create_users()
        
        # Create ownership questions
        self.create_ownership_questions()
        
        # Create items
        self.create_items()
        
        self.stdout.write(self.style.SUCCESS('Seed data created successfully!'))

    def create_categories(self):
        categories = [
            {'name': 'Electronics', 'icon': '📱'},
            {'name': 'Stationery', 'icon': '✏️'},
            {'name': 'Accessories', 'icon': '👜'},
            {'name': 'Clothing', 'icon': '👕'},
            {'name': 'ID Cards', 'icon': '🆔'},
            {'name': 'Others', 'icon': '📦'},
        ]
        
        for cat_data in categories:
            category, created = Category.objects.get_or_create(
                name=cat_data['name'],
                defaults={'icon': cat_data['icon']}
            )
            if created:
                self.stdout.write(f'Created category: {category.name}')

    def create_tags(self):
        tag_names = [
            'black', 'white', 'blue', 'red', 'green', 'yellow', 'brown', 'gray',
            'small', 'medium', 'large', 'new', 'old', 'damaged', 'leather',
            'plastic', 'metal', 'fabric', 'samsung', 'apple', 'sony', 'hp',
            'dell', 'nike', 'adidas', 'backpack', 'wallet', 'keys', 'charger',
            'headphones', 'notebook', 'pen', 'pencil', 'calculator', 'umbrella'
        ]
        
        for tag_name in tag_names:
            tag, created = Tag.objects.get_or_create(name=tag_name)
            if created:
                self.stdout.write(f'Created tag: {tag.name}')

    def create_users(self):
        # Create demo users
        users_data = [
            {'username': 'john_student', 'email': 'john@college.edu', 'role': 'student', 'student_id': 'ST001'},
            {'username': 'sarah_student', 'email': 'sarah@college.edu', 'role': 'student', 'student_id': 'ST002'},
            {'username': 'mike_staff', 'email': 'mike@college.edu', 'role': 'staff', 'staff_id': 'SF001'},
            {'username': 'admin_mod', 'email': 'admin@college.edu', 'role': 'moderator', 'staff_id': 'MOD001'},
            {'username': 'alice_student', 'email': 'alice@college.edu', 'role': 'student', 'student_id': 'ST003'},
            {'username': 'bob_student', 'email': 'bob@college.edu', 'role': 'student', 'student_id': 'ST004'},
        ]
        
        for user_data in users_data:
            user, created = User.objects.get_or_create(
                username=user_data['username'],
                defaults={
                    'email': user_data['email'],
                    'first_name': user_data['username'].split('_')[0].title(),
                    'last_name': user_data['username'].split('_')[1].title(),
                }
            )
            
            if created:
                user.set_password('password123')
                user.save()
                
                # Update profile
                profile = user.profile
                profile.role = user_data['role']
                profile.student_id = user_data.get('student_id')
                profile.staff_id = user_data.get('staff_id')
                profile.verified_email_domain = True
                profile.trust_score = random.uniform(0, 10)
                profile.save()
                
                self.stdout.write(f'Created user: {user.username}')

    def create_ownership_questions(self):
        categories = Category.objects.all()
        
        questions_data = [
            {
                'category': 'Electronics',
                'questions': [
                    {'text': 'What color is your device?', 'type': 'text'},
                    {'text': 'What brand is it?', 'type': 'text'},
                    {'text': 'Does it have any scratches or damage?', 'type': 'text'},
                    {'text': 'What was the last app you used?', 'type': 'text'},
                ]
            },
            {
                'category': 'Stationery',
                'questions': [
                    {'text': 'What color is the item?', 'type': 'text'},
                    {'text': 'What brand is it?', 'type': 'text'},
                    {'text': 'Does it have your name written on it?', 'type': 'text'},
                ]
            },
            {
                'category': 'Accessories',
                'questions': [
                    {'text': 'What material is it made of?', 'type': 'text'},
                    {'text': 'What color is it?', 'type': 'text'},
                    {'text': 'Does it have any unique features?', 'type': 'text'},
                ]
            }
        ]
        
        for cat_data in questions_data:
            try:
                category = categories.get(name=cat_data['category'])
                for i, q_data in enumerate(cat_data['questions']):
                    question, created = OwnershipQuestion.objects.get_or_create(
                        category=category,
                        question_text=q_data['text'],
                        defaults={
                            'question_type': q_data['type'],
                            'order': i + 1
                        }
                    )
                    if created:
                        self.stdout.write(f'Created question: {question.question_text}')
            except Category.DoesNotExist:
                continue

    def create_items(self):
        users = User.objects.filter(profile__role__in=['student', 'staff'])
        categories = Category.objects.all()
        tags = Tag.objects.all()
        
        # Lost items
        lost_items_data = [
            {
                'title': 'iPhone 13 Pro - Blue',
                'description': 'Lost my blue iPhone 13 Pro near the library. It has a black case with a small crack on the back. Very important as it contains all my study materials.',
                'category': 'Electronics',
                'location': 'Library 2nd floor',
                'tags': ['blue', 'apple', 'damaged', 'black'],
                'serial_number': 'A2341-12345',
            },
            {
                'title': 'Black Leather Wallet',
                'description': 'Small black leather wallet with student ID and some cash. Lost somewhere between cafeteria and parking lot.',
                'category': 'Accessories',
                'location': 'Cafeteria to Parking Lot',
                'tags': ['black', 'leather', 'small', 'wallet'],
            },
            {
                'title': 'Red Nike Backpack',
                'description': 'Red Nike backpack with laptop compartment. Contains textbooks and notebooks. Lost in the gym area.',
                'category': 'Accessories',
                'location': 'Gymnasium',
                'tags': ['red', 'nike', 'backpack', 'large'],
            },
            {
                'title': 'Scientific Calculator',
                'description': 'Casio scientific calculator, model FX-991EX. Has my name "John" written on the back with permanent marker.',
                'category': 'Stationery',
                'location': 'Mathematics Building Room 201',
                'tags': ['calculator', 'black', 'small'],
                'unique_marks': 'Name "John" written on back',
            },
        ]
        
        # Found items
        found_items_data = [
            {
                'title': 'Blue iPhone with Cracked Case',
                'description': 'Found an iPhone with a blue color and black case. The case has a small crack. Found it on a table in the library.',
                'category': 'Electronics',
                'location': 'Library 2nd floor, Table 15',
                'tags': ['blue', 'apple', 'damaged', 'black'],
            },
            {
                'title': 'Dark Wallet with Cards',
                'description': 'Found a dark colored wallet with some cards inside. Looks like leather material. Found near the cafeteria entrance.',
                'category': 'Accessories',
                'location': 'Cafeteria entrance',
                'tags': ['black', 'leather', 'wallet'],
            },
            {
                'title': 'Sports Backpack - Red Color',
                'description': 'Found a red sports backpack with books inside. Has a Nike logo. Found in the gym locker area.',
                'category': 'Accessories',
                'location': 'Gym locker room',
                'tags': ['red', 'nike', 'backpack'],
            },
            {
                'title': 'Wireless Earbuds',
                'description': 'Found white wireless earbuds in a charging case. Brand appears to be Apple AirPods. Found in the computer lab.',
                'category': 'Electronics',
                'location': 'Computer Lab B',
                'tags': ['white', 'apple', 'headphones', 'small'],
            },
            {
                'title': 'Student ID Card',
                'description': 'Found a student ID card for someone named "Alice Johnson". Found it near the main entrance.',
                'category': 'ID Cards',
                'location': 'Main entrance',
                'tags': ['id-card'],
            },
        ]
        
        # Create lost items
        for item_data in lost_items_data:
            try:
                category = categories.get(name=item_data['category'])
                user = random.choice(users)
                
                item = Item.objects.create(
                    owner=user,
                    type='LOST',
                    title=item_data['title'],
                    description=item_data['description'],
                    category=category,
                    last_seen_location_text=item_data['location'],
                    date_lost=timezone.now() - timedelta(days=random.randint(1, 14)),
                    serial_number=item_data.get('serial_number'),
                    unique_marks=item_data.get('unique_marks'),
                )
                
                # Add tags
                for tag_name in item_data['tags']:
                    try:
                        tag = tags.get(name=tag_name)
                        item.tags.add(tag)
                    except Tag.DoesNotExist:
                        continue
                
                self.stdout.write(f'Created lost item: {item.title}')
                
            except Category.DoesNotExist:
                continue
        
        # Create found items
        for item_data in found_items_data:
            try:
                category = categories.get(name=item_data['category'])
                user = random.choice(users)
                
                item = Item.objects.create(
                    owner=user,
                    type='FOUND',
                    title=item_data['title'],
                    description=item_data['description'],
                    category=category,
                    found_location_text=item_data['location'],
                    date_found=timezone.now() - timedelta(days=random.randint(1, 10)),
                    held_at_campus_desk=random.choice([True, False]),
                )
                
                # Add tags
                for tag_name in item_data['tags']:
                    try:
                        tag = tags.get(name=tag_name)
                        item.tags.add(tag)
                    except Tag.DoesNotExist:
                        continue
                
                self.stdout.write(f'Created found item: {item.title}')
                
            except Category.DoesNotExist:
                continue
