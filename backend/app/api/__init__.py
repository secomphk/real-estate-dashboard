from .properties import router as properties_router
from .stats import router as stats_router
from .regions import router as regions_router
from .watchlist import router as watchlist_router
from .admin import router as admin_router
from .health import router as health_router

__all__ = [
    "properties_router", "stats_router", "regions_router",
    "watchlist_router", "admin_router", "health_router",
]
