
import logging
from pathlib import Path

def setup_logging(log_dir:str|Path)->None:
    logger = logging.getLogger("app")
    logger.setLevel(logging.INFO)
    logger.propagate=False
    if logger.handlers:
        return
    log_dir=Path(log_dir)
    log_dir.mkdir(
        parents=True,
        exist_ok=True,
    )
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    console_handler = logging.StreamHandler()
    file_handler = logging.FileHandler(
        log_dir / "app.log",
        encoding = "utf-8",
    )
    for handler in (
        console_handler,
        file_handler
    ):
        handler.setFormatter(formatter)
        logger.addHandler(handler)