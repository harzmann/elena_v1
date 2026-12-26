"""Copyright (c) 2026 Jörg Harzmann. Compact standalone telephony administration.

Share one process on the constrained pilot host. The public proxy exposes only the
OIDC-protected runtime route; the mounted controller requires the internal token.
"""

from fastapi import FastAPI

from .telephony_control import router
from .telephony_host import app as host_app

app = FastAPI(docs_url=None, openapi_url=None)
app.include_router(router)
app.mount("/internal-control", host_app)
