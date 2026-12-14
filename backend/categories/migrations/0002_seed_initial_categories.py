from django.db import migrations


CATEGORIES = [
    ('Books', 'books', 'book'),
    ('Electronics', 'electronics', 'cpu'),
    ('Laptops', 'laptops', 'laptop'),
    ('Calculators', 'calculators', 'calculator'),
    ('Stationery', 'stationery', 'pen'),
    ('Hostel Essentials', 'hostel-essentials', 'home'),
    ('Sports Equipment', 'sports-equipment', 'ball'),
    ('Other Items', 'other-items', 'box'),
]


def create_categories(apps, schema_editor):
    Category = apps.get_model('categories', 'Category')
    for name, slug, icon in CATEGORIES:
        Category.objects.get_or_create(slug=slug, defaults={'name': name, 'icon': icon})


class Migration(migrations.Migration):
    dependencies = [('categories', '0001_initial')]
    operations = [migrations.RunPython(create_categories, migrations.RunPython.noop)]
