from .apache import ServerApacheMixin
from .common import ServerCommon
from .helpers import sh_quote, valid_domain, valid_test_database
from .reports import ServerReportsMixin
from .testing import ServerTestingMixin


class ServerActions(ServerReportsMixin, ServerApacheMixin, ServerTestingMixin, ServerCommon):
    """Server actions assembled from focused feature modules."""


__all__ = ["ServerActions", "sh_quote", "valid_domain", "valid_test_database"]
