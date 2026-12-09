from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from posts.models import Category, Post


class Command(BaseCommand):
    help = "Create repeatable Bazaro demo users and listings. Safe to rerun."

    def handle(self, *args, **options):
        sellers = []
        for username, email, first, last in [
            ("demo_sara", "sara@example.test", "Sara", "Ahmadi"),
            ("demo_arman", "arman@example.test", "Arman", "Karimi"),
            ("demo_nika", "nika@example.test", "Nika", "Rad"),
        ]:
            user, created = User.objects.get_or_create(username=username, defaults={
                "email": email, "first_name": first, "last_name": last,
            })
            if created:
                user.set_password("BazaroDemo123!")
                user.save()
            sellers.append(user)

        descriptions = {
            "Bicycle": "Comfortable and well-maintained. Ready for a new owner.",
            "Furniture": "A lovely piece in great condition. Pickup can be arranged.",
            "Electronics": "Works perfectly and includes the original accessories.",
            "Home & Furniture": "Gently used, clean, and ready for its next home.",
            "Vehicles": "Reliable and cared for. Message for more details.",
        }
        listings = [
            ("City bicycle, recently tuned", "Vehicles", 8200000, sellers[0]),
            ("Oak lounge chair", "Home & Furniture", 12500000, sellers[1]),
            ("Wireless noise-cancelling headphones", "Electronics", 18900000, sellers[2]),
            ("Compact espresso machine", "Home & Furniture", 5600000, sellers[0]),
            ("Everyday mirrorless camera", "Electronics", 34000000, sellers[1]),
            ("Sunny apartment near the park", "Real Estate", 7500000000, sellers[2]),
        ]
        for title, category_title, price, owner in listings:
            category, _ = Category.objects.get_or_create(title=category_title)
            Post.objects.get_or_create(title=title, owner=owner, defaults={
                "category": category, "price": price,
                "description": descriptions.get(category_title, "A great find from a local seller."),
                "image": "https://placehold.co/800x600?text=Bazaro+Demo",
                "is_approved": True,
            })
        self.stdout.write(self.style.SUCCESS(
            "Demo data ready. Login: demo_sara / BazaroDemo123! (also demo_arman, demo_nika)"
        ))
