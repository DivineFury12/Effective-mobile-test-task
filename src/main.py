import contextlib

import fastapi

import src.core.populate_db
# import src.api.transactions.router
import src.api.auth.router
# import src.api.users.router

@contextlib.asynccontextmanager
async def lifespan(app: fastapi.FastAPI):
    await src.core.populate_db.init_admin()
    yield

app = fastapi.FastAPI(
    title='Authentication and authorization api',
    version='1.0',
    debug=True,
    lifespan=lifespan,
)
app.include_router(src.api.auth.router.router)



@app.get('/ping')
def ping():
    return {
        'status': 'ok',
    }
