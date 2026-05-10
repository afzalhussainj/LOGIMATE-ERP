"""Composite indexes for common list/report filters."""

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("opfinance", "0007_trucking_trip_links"),
    ]

    operations = [
        migrations.AddIndex(
            model_name="invoice",
            index=models.Index(fields=["tenant", "status", "document_date"], name="opfin_inv_tenant_stat_docdt"),
        ),
        migrations.AddIndex(
            model_name="expense",
            index=models.Index(fields=["tenant", "status", "document_date"], name="opfin_exp_tenant_stat_docdt"),
        ),
    ]
