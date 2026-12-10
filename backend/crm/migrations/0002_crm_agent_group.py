from django.db import migrations


def create_crm_agent_group(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    ContentType = apps.get_model("contenttypes", "ContentType")

    group, _ = Group.objects.get_or_create(name="CRM Agent")
    for model_name in ("customer", "lead", "deal", "activity"):
        content_type = ContentType.objects.filter(
            app_label="crm",
            model=model_name,
        ).first()
        if content_type is None:
            continue
        permissions = Permission.objects.filter(
            content_type=content_type,
            codename__in=[
                f"add_{model_name}",
                f"change_{model_name}",
                f"delete_{model_name}",
                f"view_{model_name}",
            ],
        )
        group.permissions.add(*permissions)

    order_content_type = ContentType.objects.filter(
        app_label="store",
        model="order",
    ).first()
    if order_content_type is not None:
        order_permissions = Permission.objects.filter(
            content_type=order_content_type,
            codename__in=("view_order", "change_order"),
        )
        group.permissions.add(*order_permissions)


def remove_crm_agent_group(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Group.objects.filter(name="CRM Agent").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("crm", "0001_initial"),
        ("auth", "0012_alter_user_first_name_max_length"),
        ("contenttypes", "0002_remove_content_type_name"),
    ]

    operations = [
        migrations.RunPython(create_crm_agent_group, remove_crm_agent_group),
    ]
