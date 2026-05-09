"""Sea Import ocean freight module."""

from django.apps import AppConfig


class SeaImportConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.sea_import"
    label = "sea_import"
    verbose_name = "Sea import"
