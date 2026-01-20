# app/models/__init__.py
from __future__ import annotations
import contextlib
from sqlalchemy.orm import configure_mappers

# ───────── Core employee & payroll models ─────────
from .employee import Employee
from .employee_earning import EmployeeEarning
from .employee_deduction import EmployeeDeduction
from .earning_amount import EarningAmount
from .employee_pay_item import EmployeePayItem
from .general_ledger import GeneralLedger
from .employee_schedule import EmployeeSchedule
from .legal_entity_earning import LegalEntityEarning
from .legal_entity_deduction import LegalEntityDeduction
from .payroll_processing_data import PayrollProcessingData
from .legal_entity_tax import LegalEntityTax
from .legal_entity_pay_data import LegalEntityPayData
from .employee_hour import EmployeeHour
from .department import Department
from .labor_code import LaborCode
from .job_title import JobTitle
from .labor_category import LaborCategory
from .etl_models import DatasetFreshness
from .employee_taxes import EmployeeTax
from .employee_punch import EmployeePunch
from .api_update_log import ApiUpdateLog
from .employee_taxes import EmployeeTax
from .provider_employee_crosswalk import ProviderEmployeeCrosswalk
from .activity_type import ActivityType
from .work_site import WorkSite
from .schedule_group import ScheduleGroup
from .aladtec_schedule import AladtecSchedule
from .aladtec_time_off import AladtecTimeOff
from .aladtec_notes import AladtecNote
from .aladtec_member import AladtecMember
from .aladtec_shift_label import AladtecShiftLabel
from .aladtec_event import AladtecEvent
from .ops_units import Unit
from .aladtec_schedule_definition import AladtecScheduleDefinition, AladtecPositionDefinition

# ───────── Canonical Paycor scheduling models ─────────
from .paycor_schedule import PaycorScheduleShift  # required single mapping
PaycorSchedulingShift = PaycorScheduleShift       # legacy alias → same class


with contextlib.suppress(Exception):
    from .activity_type import ActivityType as ActivityType
with contextlib.suppress(Exception):
    from .work_site import WorkSite as WorkSite
with contextlib.suppress(Exception):
    from .schedule_group import ScheduleGroup as ScheduleGroup
with contextlib.suppress(Exception):
    from .paycor_schedule import PaycorScheduleShift as SchedulingJob

# ───────── Optional Aladtec models ─────────
with contextlib.suppress(Exception):
    from .aladtec_schedule import AladtecSchedule  # type: ignore
with contextlib.suppress(Exception):
    from .aladtec_time_off import AladtecTimeOff  # type: ignore
with contextlib.suppress(Exception):
    from .aladtec_notes import AladtecNote  # type: ignore
with contextlib.suppress(Exception):
    from .aladtec_member import AladtecMember  # type: ignore
with contextlib.suppress(Exception):
    from .aladtec_shift_label import AladtecShiftLabel  # type: ignore
with contextlib.suppress(Exception):
    from .aladtec_event import AladtecEvent  # type: ignore


# ───────── Export surface (safe) ─────────
__all__ = [
    # Core
    "Employee",
    "EmployeeEarning",
    "EmployeeDeduction",
    "EarningAmount",
    "GeneralLedger",
    "EmployeeSchedule",
    "LegalEntityEarning",
    "LegalEntityDeduction",
    "PayrollProcessingData",
    "LegalEntityTax",
    "LegalEntityPayData",
    "EmployeeHour",
    "Department",
    "LaborCode",
    "JobTitle",
    "LaborCategory",
    "DatasetFreshness",
    "EmployeeTax",
    "EmployeePunch",
    "ApiUpdateLog",
    "EmployeePayItem",
    # Canonical scheduling
    "PaycorScheduleShift",
    "AladtecPositionDefinition",
    "AladtecScheduleDefinition"
]

# Add optionals only if present
for _name in (
    "PaycorSchedule",
    "ActivityType",
    "WorkSite",
    "ScheduleGroup",
    "SchedulingJob",
    "AladtecSchedule",
    "AladtecTimeOff",
    "AladtecNote",
    "AladtecMember",
    "AladtecShiftLabel",
    "AladtecEvent",
):
    if _name in globals():
        __all__.append(_name)

# Finalize mapping (now that patches are applied)
configure_mappers()


