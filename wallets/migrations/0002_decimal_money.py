from decimal import Decimal
from django.db import migrations, models
from django.db.models import Q


def minor_to_decimal(apps, schema_editor):
    Wallet = apps.get_model("wallets", "Wallet")
    WalletTransaction = apps.get_model("wallets", "WalletTransaction")
    RechargeIntent = apps.get_model("wallets", "RechargeIntent")
    for row in Wallet.objects.all().iterator():
        row.balance = Decimal(row.balance) / Decimal("100")
        row.save(update_fields=("balance",))
    for row in WalletTransaction.objects.all().iterator():
        row.amount = Decimal(row.amount) / Decimal("100")
        row.balance_after = Decimal(row.balance_after) / Decimal("100")
        row.save(update_fields=("amount", "balance_after"))
    for row in RechargeIntent.objects.all().iterator():
        row.amount = Decimal(row.amount) / Decimal("100")
        row.save(update_fields=("amount",))


def decimal_to_minor(apps, schema_editor):
    Wallet = apps.get_model("wallets", "Wallet")
    WalletTransaction = apps.get_model("wallets", "WalletTransaction")
    RechargeIntent = apps.get_model("wallets", "RechargeIntent")
    for row in Wallet.objects.all().iterator():
        row.balance = Decimal(row.balance) * Decimal("100")
        row.save(update_fields=("balance",))
    for row in WalletTransaction.objects.all().iterator():
        row.amount = Decimal(row.amount) * Decimal("100")
        row.balance_after = Decimal(row.balance_after) * Decimal("100")
        row.save(update_fields=("amount", "balance_after"))
    for row in RechargeIntent.objects.all().iterator():
        row.amount = Decimal(row.amount) * Decimal("100")
        row.save(update_fields=("amount",))


class Migration(migrations.Migration):
    dependencies = [("wallets", "0001_initial")]

    operations = [
        migrations.RemoveConstraint(model_name="wallet", name="wallet_balance_nonnegative"),
        migrations.RemoveConstraint(model_name="wallettransaction", name="wallet_transaction_nonzero"),
        migrations.RemoveConstraint(model_name="rechargeintent", name="recharge_positive_amount"),
        migrations.RenameField(model_name="wallet", old_name="balance_minor", new_name="balance"),
        migrations.RenameField(model_name="wallettransaction", old_name="amount_minor", new_name="amount"),
        migrations.RenameField(model_name="wallettransaction", old_name="balance_after_minor", new_name="balance_after"),
        migrations.RenameField(model_name="rechargeintent", old_name="amount_minor", new_name="amount"),
        migrations.AlterField(model_name="wallet", name="balance", field=models.DecimalField(decimal_places=2, default="0.00", max_digits=12)),
        migrations.AlterField(model_name="wallettransaction", name="amount", field=models.DecimalField(decimal_places=2, help_text="Signed amount in currency units", max_digits=12)),
        migrations.AlterField(model_name="wallettransaction", name="balance_after", field=models.DecimalField(decimal_places=2, max_digits=12)),
        migrations.AlterField(model_name="rechargeintent", name="amount", field=models.DecimalField(decimal_places=2, max_digits=12)),
        migrations.RunPython(minor_to_decimal, decimal_to_minor),
        migrations.AddConstraint(model_name="wallet", constraint=models.CheckConstraint(check=Q(balance__gte=0), name="wallet_balance_nonnegative")),
        migrations.AddConstraint(model_name="wallettransaction", constraint=models.CheckConstraint(check=~Q(amount=0), name="wallet_transaction_nonzero")),
        migrations.AddConstraint(model_name="rechargeintent", constraint=models.CheckConstraint(check=Q(amount__gt=0), name="recharge_positive_amount")),
    ]
