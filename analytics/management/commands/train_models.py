from django.core.management.base import BaseCommand

from analytics.ml.train import train_all
from notifications.services import notify_high_dropout_risk_after_training


class Command(BaseCommand):
    help = "Train sklearn models from DB aggregates and save to media/models/*.joblib"

    def handle(self, *args, **options):
        self.stdout.write("Training models from current database…")
        summary = train_all()
        for key, msg in summary.items():
            self.stdout.write(self.style.NOTICE(f"{key}: {msg}"))
        n_alert = notify_high_dropout_risk_after_training()
        self.stdout.write(self.style.NOTICE(f"high-risk student alerts created: {n_alert}"))
        self.stdout.write(self.style.SUCCESS("Done."))
