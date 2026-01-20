# app/models/etl_models.py
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from app.extensions import db  # keep consistent with the rest of the app

logger = logging.getLogger(__name__)


@dataclass
class DatasetFreshness:
    job_name: str
    last_success: Optional[datetime]
    max_window_end: Optional[datetime]
    seconds_since_success: Optional[int]
    seconds_data_latency: Optional[int]


def _rollback_safe() -> None:
    try:
        db.session.rollback()
    except Exception:
        pass


def get_dataset_freshness(job_name: str) -> DatasetFreshness:
    """
    Returns dataset freshness info from ops.v_dataset_freshness if it exists.
    Degrades silently (no exception) if the view is missing or the query fails.
    """
    # Fast existence check to avoid noisy errors on missing view.
    try:
        exists_row = db.session.execute(
            text("select to_regclass('ops.v_dataset_freshness') as obj")
        ).fetchone()
        if not exists_row or not (exists_row[0] or getattr(exists_row, "obj", None)):
            return DatasetFreshness(job_name, None, None, None, None)
    except SQLAlchemyError:
        _rollback_safe()
        # Don't spam logs on every page load; keep this quiet.
        return DatasetFreshness(job_name, None, None, None, None)

    sql = """
        SELECT job_name,
               last_success,
               max_window_end,
               seconds_since_success,
               seconds_data_latency
          FROM ops.v_dataset_freshness
         WHERE job_name = :job
    """
    try:
        row = db.session.execute(text(sql), {"job": job_name}).fetchone()
    except SQLAlchemyError as e:
        _rollback_safe()
        # One concise warning is fine; this catches view perms, type issues, etc.
        logger.warning("get_dataset_freshness(%s) failed: %s", job_name, e)
        return DatasetFreshness(job_name, None, None, None, None)

    if not row:
        return DatasetFreshness(job_name, None, None, None, None)

    # Works for SQLAlchemy Row or tuple
    try:
        job, last_success, max_window_end, sec_since, sec_latency = tuple(row)
    except Exception:
        job = getattr(row, "job_name", job_name)
        last_success = getattr(row, "last_success", None)
        max_window_end = getattr(row, "max_window_end", None)
        sec_since = getattr(row, "seconds_since_success", None)
        sec_latency = getattr(row, "seconds_data_latency", None)

    return DatasetFreshness(job or job_name, last_success, max_window_end, sec_since, sec_latency)
