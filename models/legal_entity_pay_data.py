from app.extensions import db  # Ensure you import db from your app factory

class LegalEntityPayData(db.Model):
    __tablename__ = "legal_entity_pay_data"

    id = db.Column(db.String, primary_key=True)  # Unique ID (from API or generated)
    employee_id = db.Column(db.String, nullable=True)
    check_date = db.Column(db.DateTime, nullable=True)
    process_date = db.Column(db.DateTime, nullable=True)
    legal_entity = db.Column(db.JSON, nullable=True)  # Store as JSON (id and url)
    employee_paystub = db.Column(db.JSON, nullable=True)  # Store as JSON (id and url)

    def to_dict(self):
        """Return dictionary representation of the model."""
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}
