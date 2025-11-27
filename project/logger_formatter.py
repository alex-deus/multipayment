import logging

from json_log_formatter import VerboseJSONFormatter

from django.conf import settings
from django.utils import timezone


class JSONFormatter(VerboseJSONFormatter):
    def json_record(self, message: str, extra: dict, record: logging.LogRecord) -> dict:
        if "request" in extra:
            del extra["request"]

        extra["message"] = message
        # extra['user_id'] = current_user_id()
        # extra['ip'] = current_ip()

        extra["level"] = record.levelname
        extra["name"] = record.name

        extra["branch"] = settings.BRANCH
        extra["commit"] = settings.COMMIT

        if "time" not in extra:
            extra["time"] = timezone.now()

        if record.exc_info:
            extra["exc_info"] = self.formatException(record.exc_info)

        return extra
