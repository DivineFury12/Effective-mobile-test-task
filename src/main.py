import contextlib

import fastapi

import src.api.admin.router
import src.api.auth.router
import src.api.businness_logic.router
import src.api.users.router
import src.api.permissions.router
import src.core.populate_db
import src.core.middleware

@contextlib.asynccontextmanager
async def lifespan(app: fastapi.FastAPI):
    await src.core.populate_db.init_admin_and_test_data()
    yield

app = fastapi.FastAPI(
    title='Authentication and authorization api',
    version='1.0',
    debug=True,
    lifespan=lifespan,
)

app.add_middleware(src.core.middleware.DBAuthMiddleware)

app.include_router(src.api.admin.router.router)
app.include_router(src.api.auth.router.router)
app.include_router(src.api.users.router.router)
app.include_router(src.api.permissions.router.router)
app.include_router(src.api.businness_logic.router.router)



@app.get('/ping')
def ping():
    return {
        'status': 'ok',
    }
