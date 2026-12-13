from django.apps import AppConfig
from django.conf import settings


class QaHooksConfig(AppConfig):
    name = "qa_hooks"
    default_auto_field = "django.db.models.BigAutoField"

    def ready(self) -> None:
        from .bugs import check_profile

        check_profile(settings.BUG_PROFILE)
