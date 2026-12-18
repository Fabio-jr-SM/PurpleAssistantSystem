from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("users", "0007_repair_legacy_user_name_encoding"),
    ]

    operations = [
        migrations.AlterField(
            model_name="profile",
            name="role",
            field=models.CharField(
                choices=[
                    ("admin", "Administrador"),
                    ("teacher", "Professor"),
                    ("user", "Aluno"),
                ],
                default="user",
                max_length=20,
            ),
        ),
    ]
