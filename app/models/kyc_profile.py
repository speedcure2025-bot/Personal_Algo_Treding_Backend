"""KYC profile model."""

from sqlalchemy import Boolean, Column, DateTime, func, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSON
import uuid

from app.db.base import Base


class KycProfile(Base):
    __tablename__ = "kyc_profiles"

    id = Column(String, primary_key=True, default=lambda: f"KYC-{uuid.uuid4().hex[:8].upper()}")
    status = Column(String, nullable=False, default="NOT_STARTED")  # NOT_STARTED | IN_PROGRESS | SUBMITTED | UNDER_REVIEW | ACTION_REQUIRED | APPROVED | REJECTED
    personal_details = Column(JSON, nullable=True)
    identity_details = Column(JSON, nullable=True)
    address_details = Column(JSON, nullable=True)
    bank_details = Column(JSON, nullable=True)
    documents = Column(JSON, nullable=True)  # list of document metadata
    declarations = Column(JSON, nullable=True)
    submission = Column(JSON, nullable=True)
    review = Column(JSON, nullable=True)
    resubmission_count = Column(Integer, default=0, nullable=False)
    timeline = Column(JSON, nullable=True)  # list of timeline events
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


    created_at = Column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self):  # pragma: no cover
        return f"<KycProfile(id={self.id}, status={self.status})>"
