from decimal import Decimal
from django.db import migrations, models
from django.db.models import Q


def minor_to_decimal(apps, schema_editor):
    ConsultationSession = apps.get_model("consultations", "ConsultationSession")
    SessionMinuteCharge = apps.get_model("consultations", "SessionMinuteCharge")
    ConsultantProfile = apps.get_model("consultations", "ConsultantProfile")
    for row in ConsultationSession.objects.all().iterator():
        row.rate_per_minute = Decimal(row.rate_per_minute) / Decimal("100")
        row.save(update_fields=("rate_per_minute",))
    for row in SessionMinuteCharge.objects.all().iterator():
        row.amount = Decimal(row.amount) / Decimal("100")
        row.save(update_fields=("amount",))
    for row in ConsultantProfile.objects.all().iterator():
        row.rate_per_minute = Decimal(row.rate_per_minute) / Decimal("100")
        row.save(update_fields=("rate_per_minute",))


def decimal_to_minor(apps, schema_editor):
    ConsultationSession = apps.get_model("consultations", "ConsultationSession")
    SessionMinuteCharge = apps.get_model("consultations", "SessionMinuteCharge")
    ConsultantProfile = apps.get_model("consultations", "ConsultantProfile")
    for row in ConsultationSession.objects.all().iterator():
        row.rate_per_minute = Decimal(row.rate_per_minute) * Decimal("100")
        row.save(update_fields=("rate_per_minute",))
    for row in SessionMinuteCharge.objects.all().iterator():
        row.amount = Decimal(row.amount) * Decimal("100")
        row.save(update_fields=("amount",))
    for row in ConsultantProfile.objects.all().iterator():
        row.rate_per_minute = Decimal(row.rate_per_minute) * Decimal("100")
        row.save(update_fields=("rate_per_minute",))


class Migration(migrations.Migration):
    dependencies = [("consultations", "0001_initial"), ("wallets", "0002_decimal_money")]

    operations = [
        migrations.RemoveConstraint(model_name="consultationsession", name="session_rate_positive"),
        migrations.RemoveConstraint(model_name="consultantprofile", name="consultant_rate_positive"),
        migrations.RenameField(model_name="consultationsession", old_name="rate_per_minute_minor", new_name="rate_per_minute"),
        migrations.RenameField(model_name="sessionminutecharge", old_name="amount_minor", new_name="amount"),
        migrations.RenameField(model_name="consultantprofile", old_name="rate_per_minute_minor", new_name="rate_per_minute"),
        migrations.AlterField(model_name="consultationsession", name="rate_per_minute", field=models.DecimalField(decimal_places=2, max_digits=12)),
        migrations.AlterField(model_name="sessionminutecharge", name="amount", field=models.DecimalField(decimal_places=2, max_digits=12)),
        migrations.AlterField(model_name="consultantprofile", name="rate_per_minute", field=models.DecimalField(decimal_places=2, max_digits=12)),
        migrations.RunPython(minor_to_decimal, decimal_to_minor),
        migrations.AddConstraint(model_name="consultationsession", constraint=models.CheckConstraint(check=Q(rate_per_minute__gt=0), name="session_rate_positive")),
        migrations.AddConstraint(model_name="consultantprofile", constraint=models.CheckConstraint(check=Q(rate_per_minute__gt=0), name="consultant_rate_positive")),
        migrations.AddConstraint(model_name="consultationsession", constraint=models.UniqueConstraint(condition=Q(status="ACTIVE"), fields=("customer",), name="one_active_session_per_customer")),
        migrations.AddConstraint(model_name="consultationsession", constraint=models.UniqueConstraint(condition=Q(status="ACTIVE"), fields=("consultant",), name="one_active_session_per_consultant")),
    ]
