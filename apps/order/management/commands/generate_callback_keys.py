import base64
import hashlib

from ecdsa import SigningKey

from django.core.management.base import BaseCommand

from apps.order.models import Config


class Command(BaseCommand):
    def handle(self, *args, **options):
        private_key = SigningKey.generate(hashfunc=hashlib.sha512)
        private = private_key.to_pem()
        public = private_key.verifying_key.to_pem()

        config: Config = Config.get_solo()
        config.callback_public_key_base64 = base64.b64encode(public).decode()
        config.callback_private_key_base64 = base64.b64encode(private).decode()
        config.save()
