
# app/models/payroll_processing_data.py

from app.extensions import db  # Use your Flask-SQLAlchemy instance

class PayrollProcessingData(db.Model):
    __tablename__ = "payroll_processing_data"

    id = db.Column(db.String, primary_key=True)
    planner_id = db.Column(db.String, nullable=False)
    check_date = db.Column(db.DateTime, nullable=True)
    process_date = db.Column(db.DateTime, nullable=True)
    period_start_date = db.Column(db.DateTime, nullable=True)
    period_end_date = db.Column(db.DateTime, nullable=True)
    pay_group = db.Column(db.String, nullable=True)
    run_type = db.Column(db.String, nullable=True)

    def to_dict(self):
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}
