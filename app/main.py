import logging
from contextlib import asynccontextmanager
from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from app.api import router, service
from app.core.config import get_settings
from app.core.database import SessionLocal

logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s %(message)s')
log = logging.getLogger(__name__)
scheduler = BackgroundScheduler(timezone='UTC')

def scheduled_advances():
    with SessionLocal() as db:
        try:
            count, amount = service.run_advances(db); log.info('advance payout run: sales=%s amount=%s', count, amount)
        except Exception:
            db.rollback(); log.exception('advance payout job failed')

@asynccontextmanager
async def lifespan(_: FastAPI):
    scheduler.add_job(scheduled_advances, 'interval', minutes=get_settings().advance_payout_interval_minutes, id='advance-payout', replace_existing=True)
    scheduler.start(); yield; scheduler.shutdown(wait=False)

app = FastAPI(title='User Payout Management System', version='1.0.0', lifespan=lifespan)
app.include_router(router)

@app.get('/health')
def health(): return {'status': 'ok'}
