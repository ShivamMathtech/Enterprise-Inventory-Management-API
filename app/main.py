import uuid
from fastapi import FastAPI,Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from app.core.config import get_settings
from app.api import auth,catalog,inventory,purchasing,transfers,counts_reports

settings=get_settings()
app=FastAPI(title=settings.app_name,version='1.0.0',description='Enterprise inventory, procurement, warehouse and stock-control API.')
app.add_middleware(CORSMiddleware,allow_origins=settings.cors_origins,allow_credentials=True,allow_methods=['*'],allow_headers=['*'])
app.add_middleware(TrustedHostMiddleware,allowed_hosts=settings.trusted_hosts or ['*'])

@app.middleware('http')
async def request_context(request:Request,call_next):
    request_id=request.headers.get('X-Request-ID') or str(uuid.uuid4())
    response=await call_next(request)
    response.headers['X-Request-ID']=request_id
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['X-Frame-Options']='DENY'
    return response

@app.exception_handler(Exception)
async def unhandled(request:Request,exc:Exception):
    if settings.debug: raise exc
    return JSONResponse(status_code=500,content={'detail':'Internal server error'})

@app.get('/health',tags=['System'])
def health(): return {'status':'healthy','service':settings.app_name}
@app.get('/ready',tags=['System'])
def ready(): return {'status':'ready'}

for router in (auth.router,catalog.router,inventory.router,purchasing.router,transfers.router,counts_reports.router):
    app.include_router(router,prefix=settings.api_v1_prefix)
