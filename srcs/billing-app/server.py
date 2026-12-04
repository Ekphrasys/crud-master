"""Lance la Billing API : `python server.py`"""
import logging

from app.consumer import run
from app.database import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
# pika est très bavard en INFO : on ne garde que ses avertissements
logging.getLogger("pika").setLevel(logging.WARNING)

if __name__ == "__main__":
    init_db()
    run()
