from rest_framework.parsers import FormParser

__all__ = ["Netex24Parser"]


class Netex24Parser(FormParser):
    media_type = "application/json"
