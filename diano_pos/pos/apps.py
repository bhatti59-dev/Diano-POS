# pos/apps.py
from django.apps import AppConfig

class PosConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "pos"

    def ready(self):
        # Import signals here so it runs after models are ready
        from . import signals  # noqa
