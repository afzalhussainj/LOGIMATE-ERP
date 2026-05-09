"""Sea Export ocean freight module."""

from django.apps import AppConfig


class SeaExportConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.sea_export"
    label = "sea_export"
    verbose_name = "Sea export"
