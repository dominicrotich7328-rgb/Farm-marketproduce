from django.core.management.base import BaseCommand
from marketplace.models import Product, Seller


class Command(BaseCommand):
    help = 'Seed the marketplace with sample sellers and products.'

    def handle(self, *args, **options):
        Seller.objects.all().delete()
        Product.objects.all().delete()

        sellers = [
            {
                'name': 'Green Valley Farms',
                'bio': 'Family-run farm specializing in seasonal vegetables and herbs.',
                'email': 'hello@greenvalley.farm',
                'phone': '555-123-4567',
                'city': 'Springfield',
                'state': 'IL',
            },
            {
                'name': 'Sunrise Apiary',
                'bio': 'Bee-friendly produce harvested with care.',
                'email': 'honey@sunriseapiary.com',
                'phone': '555-987-6543',
                'city': 'Boulder',
                'state': 'CO',
            },
            {
                'name': 'Baringo Honey Collective',
                'bio': 'Premium raw honey from the natural beehives of Baringo County, Kenya. Sustainably harvested and pure.',
                'email': 'info@baringohoney.ke',
                'phone': '+254-712-345678',
                'city': 'Kabarnet',
                'state': 'Baringo County',
            },
            {
                'name': 'Kabarnet Dairy Cooperative',
                'bio': 'Local dairy cooperative providing fresh milk from Baringo County farms.',
                'email': 'milk@kabarnetdairy.co.ke',
                'phone': '+254-712-987654',
                'city': 'Kabarnet',
                'state': 'Baringo County',
            },
        ]

        seller_objects = []
        for seller_data in sellers:
            seller_objects.append(Seller.objects.create(**seller_data))

        sample_products = [
            {
                'seller': seller_objects[0],
                'name': 'Fresh Tomatoes',
                'description': 'Ripe heirloom tomatoes picked fresh from the farm.',
                'price': '20.00',
                'address': '210 Orchard Lane',
                'city': 'Springfield',
                'state': 'IL',
                'latitude': 39.7817,
                'longitude': -89.6501,
            },
            {
                'seller': seller_objects[0],
                'name': 'Watermelons',
                'description': 'Sweet, juicy watermelons grown locally and harvested at peak ripeness.',
                'price': '6.00',
                'address': '210 Orchard Lane',
                'city': 'Springfield',
                'state': 'IL',
                'latitude': 39.7817,
                'longitude': -89.6501,
            },
            {
                'seller': seller_objects[0],
                'name': 'Mangoes',
                'description': 'Sweet ripe mangoes, sold per piece.',
                'price': '20.00',
                'address': '210 Orchard Lane',
                'city': 'Springfield',
                'state': 'IL',
                'latitude': 39.7817,
                'longitude': -89.6501,
            },
            {
                'seller': seller_objects[0],
                'name': 'Ovacados',
                'description': 'Creamy avocados (ovacados) sold per piece.',
                'price': '40.00',
                'address': '210 Orchard Lane',
                'city': 'Springfield',
                'state': 'IL',
                'latitude': 39.7817,
                'longitude': -89.6501,
            },
            {
                'seller': seller_objects[0],
                'name': 'Bananas',
                'description': 'Sweet bananas, sold per bunch or piece.',
                'price': '15.00',
                'address': '210 Orchard Lane',
                'city': 'Springfield',
                'state': 'IL',
                'latitude': 39.7817,
                'longitude': -89.6501,
            },
            {
                'seller': seller_objects[2],
                'name': 'Kenyan Watermelon',
                'description': 'Fresh watermelon grown in Kenya, harvested at peak ripeness and ready for market.',
                'price': '120.00',
                'address': 'Baringo Farm Road',
                'city': 'Kabarnet',
                'state': 'Baringo County',
                'latitude': 0.515,
                'longitude': 35.9,
            },
            {
                'seller': seller_objects[3],
                'name': 'Fresh Milk',
                'description': 'Pure milk sold per litre, chilled and bottled locally in Kenya. Popular in Baringo County and the Nakuru milk markets.',
                'price': '60.00',
                'address': 'Kabarnet Dairy Farm',
                'city': 'Kabarnet',
                'state': 'Baringo County',
                'latitude': 0.515,
                'longitude': 35.9,
            },
            {
                'seller': seller_objects[2],
                'name': 'Baringo Raw Honey',
                'description': 'Pure raw honey from natural beehives in Baringo County, Kenya. Rich, golden, and sustainably harvested.',
                'price': '150.00',
                'address': 'Kabarnet Market, Baringo County',
                'city': 'Kabarnet',
                'state': 'Baringo County',
                'latitude': 0.515,
                'longitude': 35.9,
            },
        ]

        for product_data in sample_products:
            Product.objects.create(**product_data)

        self.stdout.write(self.style.SUCCESS('Seeded sample sellers and products.'))
