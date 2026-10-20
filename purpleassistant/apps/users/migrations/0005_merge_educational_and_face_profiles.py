from django.db import migrations


class Migration(migrations.Migration):
    """Join the educational-profile and facial-recognition migration branches."""

    dependencies = [
        ("users", "0002_profile_educational_preferences"),
        ("users", "0004_alter_profile_face_image"),
    ]

    operations = []
