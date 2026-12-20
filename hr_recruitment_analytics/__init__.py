"""HR Recruitment Analytics — pipeline, scoring, and hiring analytics."""
from .api import RecruitmentAPI
from .config import Settings, STAGES
from .errors import (DuplicateError, NotFoundError, RecruitmentError,
                     StateError, ValidationError)
from .storage import Store

__version__ = "1.0.0"
__all__ = ["RecruitmentAPI", "Settings", "STAGES", "Store", "RecruitmentError",
           "ValidationError", "NotFoundError", "DuplicateError", "StateError",
           "__version__"]
