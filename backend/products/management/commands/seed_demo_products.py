import secrets
from pathlib import Path

from PIL import Image
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files import File
from django.core.management.base import BaseCommand, CommandError
from django.core.files.storage import default_storage
from django.db import connection, transaction
from django.utils.text import slugify

from accounts.models import UserProfile
from categories.models import Category
from products.models import Product, ProductImage


SELLERS = (
    {
        'username': 'demo_seller_books',
        'first_name': 'Aarav',
        'last_name': 'Sharma',
        'email': 'aarav.demo@example.test',
        'location': 'North Campus',
        'bio': 'Engineering student sharing books and study essentials.',
    },
    {
        'username': 'demo_seller_tech',
        'first_name': 'Priya',
        'last_name': 'Nair',
        'email': 'priya.demo@example.test',
        'location': 'Central Campus',
        'bio': 'Carefully maintained electronics and laptops from my study setup.',
    },
    {
        'username': 'demo_seller_hostel',
        'first_name': 'Kabir',
        'last_name': 'Verma',
        'email': 'kabir.demo@example.test',
        'location': 'University Hostel',
        'bio': 'Useful hostel and desk items; happy to arrange campus pickup.',
    },
    {
        'username': 'demo_seller_sports',
        'first_name': 'Ananya',
        'last_name': 'Rao',
        'email': 'ananya.demo@example.test',
        'location': 'South Campus',
        'bio': 'Sports gear and everyday campus finds in good condition.',
    },
)

CATEGORIES = (
    ('Books', 'book'),
    ('Electronics', 'cpu'),
    ('Laptops', 'laptop'),
    ('Calculators', 'calculator'),
    ('Stationery', 'pencil'),
    ('Hostel Essentials', 'home'),
    ('Sports Equipment', 'activity'),
    ('Other Items', 'grid'),
)

PRODUCTS = (
    {
        'key': 'engineering-mathematics',
        'title': 'Engineering Mathematics – Semester I & II',
        'description': 'I used this standard engineering mathematics text for first-year classes. The worked examples are easy to follow and the pages are clean, with only a few pencil notes in the margins. Good companion for exam revision.',
        'price': '420.00', 'category': 'Books', 'condition': 'good', 'quantity': 2,
        'seller': 'demo_seller_books', 'location': 'North Campus',
    },
    {
        'key': 'python-programming',
        'title': 'Python Programming: A Practical Introduction',
        'description': 'Bought for an introductory programming elective and kept in excellent shape. Includes beginner-friendly examples and exercises; no pages are missing. Selling because I now use the online course material.',
        'price': '350.00', 'category': 'Books', 'condition': 'like_new', 'quantity': 1,
        'seller': 'demo_seller_books', 'location': 'North Campus',
    },
    {
        'key': 'dbms-textbook',
        'title': 'Database System Concepts – Course Edition',
        'description': 'Helpful reference for DBMS, SQL, normalization and transactions. The cover has light shelf wear, but the inside is clean. I can meet near the library for pickup.',
        'price': '580.00', 'category': 'Books', 'condition': 'good', 'quantity': 1,
        'seller': 'demo_seller_books', 'location': 'Central Library',
    },
    {
        'key': 'data-structures',
        'title': 'Data Structures and Algorithms in C',
        'description': 'Used during my second semester for labs and interview practice. Clear explanations of lists, trees, graphs and sorting, with a few neat underlines. All pages and binding are intact.',
        'price': '390.00', 'category': 'Books', 'condition': 'used', 'quantity': 1,
        'seller': 'demo_seller_books', 'location': 'North Campus',
    },
    {
        'key': 'wireless-mouse',
        'title': 'Logitech-Style Wireless Optical Mouse',
        'description': 'Reliable 2.4 GHz wireless mouse from my laptop setup. Scroll wheel and clicks work properly; receiver is included. Selling after switching to a trackpad.',
        'price': '450.00', 'category': 'Electronics', 'condition': 'good', 'quantity': 2,
        'seller': 'demo_seller_tech', 'location': 'Central Campus',
    },
    {
        'key': 'mechanical-keyboard',
        'title': 'Compact Mechanical Keyboard',
        'description': 'Compact wired keyboard with a satisfying tactile feel, used for one semester. Keys have been tested and the USB cable is included. Small cosmetic marks on the frame only.',
        'price': '1250.00', 'category': 'Electronics', 'condition': 'like_new', 'quantity': 1,
        'seller': 'demo_seller_tech', 'location': 'Central Campus',
    },
    {
        'key': 'headphones',
        'title': 'Over-Ear Wired Study Headphones',
        'description': 'Comfortable over-ear headphones with clear audio and an in-line mic. Great for lectures and library study. Fully working; ear pads are clean and the original cable is included.',
        'price': '899.00', 'category': 'Electronics', 'condition': 'good', 'quantity': 1,
        'seller': 'demo_seller_tech', 'location': 'Central Campus',
    },
    {
        'key': 'hp-laptop',
        'title': 'HP 14-inch Student Laptop',
        'description': 'My dependable HP laptop for assignments and browsing. Used, reset and ready for a new student; charger included. Battery holds a few hours and there are normal signs of use on the lid.',
        'price': '18500.00', 'category': 'Laptops', 'condition': 'used', 'quantity': 1,
        'seller': 'demo_seller_tech', 'location': 'Central Campus',
    },
    {
        'key': 'dell-laptop',
        'title': 'Dell Inspiron Laptop – Lightly Used',
        'description': 'Lightly used Dell Inspiron in very good cosmetic condition. Works well for classes, documents and video calls. Includes the original charger; happy to let you inspect it before buying.',
        'price': '27500.00', 'category': 'Laptops', 'condition': 'like_new', 'quantity': 1,
        'seller': 'demo_seller_tech', 'location': 'Central Campus',
    },
    {
        'key': 'scientific-calculator',
        'title': 'Casio Scientific Calculator (fx-991 series)',
        'description': 'Genuine Casio scientific calculator used through my engineering maths courses. All buttons and display work correctly. A small name label is on the back; no original box.',
        'price': '850.00', 'category': 'Calculators', 'condition': 'good', 'quantity': 2,
        'seller': 'demo_seller_books', 'location': 'North Campus',
    },
    {
        'key': 'notebook-set',
        'title': 'A4 Ruled Notebook Set – 5 Books',
        'description': 'Five unused A4 ruled notebooks left over from the semester. Sturdy covers and plenty of pages for lecture notes. Selling the set together at a student-friendly price.',
        'price': '220.00', 'category': 'Stationery', 'condition': 'new', 'quantity': 3,
        'seller': 'demo_seller_books', 'location': 'North Campus',
    },
    {
        'key': 'drawing-kit',
        'title': 'Engineering Drawing Kit with Instruments',
        'description': 'Complete drawing kit with scale, set squares, compass and pencil accessories. Used for one semester and everything is present in the case. Useful for first-year engineering drawing.',
        'price': '320.00', 'category': 'Stationery', 'condition': 'good', 'quantity': 1,
        'seller': 'demo_seller_books', 'location': 'North Campus',
    },
    {
        'key': 'stationery-bundle',
        'title': 'Everyday Stationery Bundle',
        'description': 'Bundle of pens, highlighters, sticky notes and a few unopened refills. I bought extras at the start of term and do not need them now. Items shown are included.',
        'price': '180.00', 'category': 'Stationery', 'condition': 'like_new', 'quantity': 2,
        'seller': 'demo_seller_hostel', 'location': 'University Hostel',
    },
    {
        'key': 'study-lamp',
        'title': 'LED Study Table Lamp',
        'description': 'Space-saving LED lamp that I used at my hostel desk. The light is even and the flexible neck still holds its position. Works perfectly; selling because I am moving out.',
        'price': '550.00', 'category': 'Hostel Essentials', 'condition': 'good', 'quantity': 1,
        'seller': 'demo_seller_hostel', 'location': 'University Hostel',
    },
    {
        'key': 'desk-organizer',
        'title': 'Wood-Finish Desk Organizer',
        'description': 'Keeps notebooks, pens and small accessories tidy on a study table. Clean and sturdy, with a few minor marks from regular hostel use. Fits neatly beside a laptop.',
        'price': '280.00', 'category': 'Hostel Essentials', 'condition': 'good', 'quantity': 2,
        'seller': 'demo_seller_hostel', 'location': 'University Hostel',
    },
    {
        'key': 'water-bottle',
        'title': 'Insulated Stainless-Steel Water Bottle',
        'description': 'Reusable insulated bottle for classes and the gym. Lightly used, thoroughly cleaned and still seals properly. No dents; selling as I received another bottle as a gift.',
        'price': '400.00', 'category': 'Hostel Essentials', 'condition': 'like_new', 'quantity': 1,
        'seller': 'demo_seller_hostel', 'location': 'University Hostel',
    },
    {
        'key': 'cricket-bat',
        'title': 'English Willow-Style Cricket Bat',
        'description': 'Practice bat used for a few friendly matches on campus. Good grip and straight blade, with normal ball marks from use. Please inspect it at pickup before deciding.',
        'price': '1100.00', 'category': 'Sports Equipment', 'condition': 'good', 'quantity': 1,
        'seller': 'demo_seller_sports', 'location': 'South Campus Ground',
    },
    {
        'key': 'football',
        'title': 'Training Football – Size 5',
        'description': 'Size 5 training football used during the last term. Holds air well and is suitable for practice or casual games. Surface has some scuffs but no damage.',
        'price': '650.00', 'category': 'Sports Equipment', 'condition': 'used', 'quantity': 2,
        'seller': 'demo_seller_sports', 'location': 'South Campus Ground',
    },
    {
        'key': 'college-backpack',
        'title': 'Water-Resistant College Backpack',
        'description': 'Roomy everyday backpack with a padded laptop sleeve and several compartments. Used for one semester; zips and straps are all in good shape. Selling after upgrading to a smaller bag.',
        'price': '950.00', 'category': 'Other Items', 'condition': 'good', 'quantity': 1,
        'seller': 'demo_seller_sports', 'location': 'South Campus',
    },
    {
        'key': 'desk-accessories',
        'title': 'Minimal Desk Accessories Set',
        'description': 'A tidy desk set with a pen cup, small tray and notebook stand. I used it in my hostel room for one term; everything is clean and in good condition.',
        'price': '350.00', 'category': 'Other Items', 'condition': 'like_new', 'quantity': 1,
        'seller': 'demo_seller_hostel', 'location': 'University Hostel',
    },
)


class Command(BaseCommand):
    help = 'Create local development demo sellers, products, and product images.'

    def handle(self, *args, **options):
        self._check_development_database()
        assets = self._validate_assets()
        new_credentials = []
        created_sellers = 0
        created_products = 0
        created_images = 0
        created_categories = 0

        with transaction.atomic():
            user_model = get_user_model()
            sellers = {}
            for seller_data in SELLERS:
                seller, created, password = self._get_or_create_seller(user_model, seller_data)
                sellers[seller_data['username']] = seller
                if created:
                    created_sellers += 1
                    new_credentials.append((seller.username, password))

            categories = {}
            for name, icon in CATEGORIES:
                category, created = self._get_or_create_category(name, icon)
                categories[name] = category
                created_categories += int(created)

            for product_data in PRODUCTS:
                asset_path, image_name = assets[product_data['key']]
                product, created = Product.objects.get_or_create(
                    seed_key=product_data['key'],
                    defaults={
                        'seller': sellers[product_data['seller']],
                        'category': categories[product_data['category']],
                        'title': product_data['title'],
                        'description': product_data['description'],
                        'price': product_data['price'],
                        'condition': product_data['condition'],
                        'quantity': product_data['quantity'],
                        'is_available': True,
                        'location': product_data['location'],
                    },
                )
                created_products += int(created)
                if not ProductImage.objects.filter(product=product).exists():
                    target_path = f'products/demo/{product_data["key"]}.jpg'
                    if not default_storage.exists(target_path):
                        with asset_path.open('rb') as image_file:
                            default_storage.save(target_path, File(image_file))
                    ProductImage.objects.create(
                        product=product,
                        image=image_name,
                        is_primary=True,
                    )
                    created_images += 1

        if new_credentials:
            credentials_file = self._save_local_credentials(new_credentials)
            self.stdout.write(f'New demo credentials saved locally to {credentials_file}.')

        self.stdout.write(self.style.SUCCESS(
            'Demo seed complete: '
            f'{created_sellers} sellers, {created_categories} categories, '
            f'{created_products} products, {created_images} images created.'
        ))
        self.stdout.write(
            f'Current seeded totals: {Product.objects.filter(seed_key__isnull=False).count()} products, '
            f'{ProductImage.objects.filter(product__seed_key__isnull=False).count()} linked images.'
        )

    def _check_development_database(self):
        if not settings.DEBUG:
            raise CommandError('Demo seeding is disabled unless DEBUG=True.')
        if connection.vendor != 'postgresql':
            raise CommandError('Demo seeding requires the configured PostgreSQL database; no fallback is allowed.')

        database = connection.settings_dict
        host = str(database.get('HOST', '')).strip().lower()
        name = str(database.get('NAME', '')).strip().lower()
        if host not in {'localhost', '127.0.0.1', '::1'}:
            raise CommandError('Demo seeding is allowed only for a local PostgreSQL host.')
        if 'prod' in name or 'production' in name:
            raise CommandError('Demo seeding is not allowed for a production-named database.')

        connection.ensure_connection()

    def _validate_assets(self):
        asset_root = settings.BASE_DIR / 'seed_assets' / 'products'
        assets = {}
        missing = []
        for product in PRODUCTS:
            path = asset_root / f'{product["key"]}.jpg'
            if not path.is_file():
                missing.append(path.name)
                continue
            try:
                with Image.open(path) as image:
                    image.verify()
            except (OSError, ValueError) as exc:
                raise CommandError(f'Product image is invalid: {path.name}') from exc
            assets[product['key']] = (
                path,
                f'products/demo/{product["key"]}.jpg',
            )
        if missing:
            raise CommandError('Missing demo image assets: ' + ', '.join(missing))
        return assets

    def _get_or_create_seller(self, user_model, seller_data):
        seller = user_model.objects.filter(username=seller_data['username']).first()
        if seller:
            if seller.is_staff or seller.is_superuser:
                raise CommandError(
                    f'Refusing to use privileged existing account {seller.username} as a demo seller.'
                )
            return seller, False, None

        password = secrets.token_urlsafe(32)
        seller = user_model.objects.create_user(
            username=seller_data['username'],
            email=seller_data['email'],
            password=password,
            first_name=seller_data['first_name'],
            last_name=seller_data['last_name'],
        )
        UserProfile.objects.get_or_create(
            user=seller,
            defaults={
                'location': seller_data['location'],
                'college': 'CampusMart Demo University',
                'bio': seller_data['bio'],
            },
        )
        return seller, True, password

    def _get_or_create_category(self, name, icon):
        category = Category.objects.filter(name=name).first()
        if category:
            return category, False

        base_slug = slugify(name)
        slug = base_slug
        suffix = 2
        while Category.objects.filter(slug=slug).exists():
            slug = f'{base_slug}-{suffix}'
            suffix += 1
        category = Category.objects.create(name=name, slug=slug, icon=icon)
        return category, True

    def _save_local_credentials(self, credentials):
        path = settings.BASE_DIR / 'DEMO_ACCOUNTS.local.md'
        lines = [
            '',
            f'## Demo seller credentials created during seed run',
            '',
            'Development-only accounts. Passwords are stored here only for local testing; '
            'Django stores hashed passwords in the database.',
            '',
        ]
        lines.extend(f'- `{username}` — `{password}`' for username, password in credentials)
        with path.open('a', encoding='utf-8') as credential_file:
            credential_file.write('\n'.join(lines) + '\n')
        return path
