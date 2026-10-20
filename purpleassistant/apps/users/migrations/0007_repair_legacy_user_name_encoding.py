from django.db import migrations


def repair_legacy_names(apps, schema_editor):
    User = apps.get_model("auth", "User")
    replacements = {
        "JosÚ Silva": "José Silva",
        "Fßbio Jr": "Fábio Jr",
    }

    for old_name, new_name in replacements.items():
        User.objects.filter(first_name=old_name).update(first_name=new_name)


class Migration(migrations.Migration):
    dependencies = [
        ("users", "0006_alter_profile_detail_level_and_more"),
    ]

    operations = [
        migrations.RunPython(repair_legacy_names, migrations.RunPython.noop),
    ]
