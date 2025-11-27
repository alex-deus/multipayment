from django.test import TestCase

from apps.order.models import Callback, Order

__all__ = ["BaseTest"]


class BaseTest(TestCase):
    maxDiff = 5000

    PUBLIC_KEY_BASE64 = "LS0tLS1CRUdJTiBQVUJMSUMgS0VZLS0tLS0KTUVrd0V3WUhLb1pJemowQ0FRWUlLb1pJemowREFRRURNZ0FFcjV1WUM5bE52d2lydnEybU1CUEU5K3loUFAycwpHVGM1Vi8vSklGT1ZPRHZ5YkNXT2JFWHluTTdtcjh4V2RBQmgKLS0tLS1FTkQgUFVCTElDIEtFWS0tLS0tCg=="  # noqa
    PRIVATE_KEY_BASE64 = "LS0tLS1CRUdJTiBFQyBQUklWQVRFIEtFWS0tLS0tCk1GOENBUUVFR0hROS9ST3l2ZUFhb3pnczNMUUp4WjhNcTUzSm94Q1FXNkFLQmdncWhrak9QUU1CQWFFMEF6SUEKQlAzUzN1WDdYZy9iTXdKSi81cS9nZ3lMRnQ0Q3IvYmx2R2tYNHFtNDRFVjBSbVdPTzNmdTg1b3ZwWTRVK1NNMgpaUT09Ci0tLS0tRU5EIEVDIFBSSVZBVEUgS0VZLS0tLS0K"  # noqa

    def assertOrdersCount(self, count: int) -> None:
        count_from_db: int = Order.objects.count()
        self.assertEqual(count_from_db, count)

    def assertOrderLogsCount(self, count: int) -> None:
        count_from_db: int = OrderLog.objects.count()
        self.assertEqual(count_from_db, count)

    def assertCallbacksCount(self, count: int) -> None:
        count_from_db: int = Callback.objects.count()
        self.assertEqual(count_from_db, count)
