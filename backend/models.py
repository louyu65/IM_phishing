import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import relationship

from backend.database import Base


def generate_tracking_id():
    return uuid.uuid4().hex[:16]


class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    template_id = Column(Integer, ForeignKey("templates.id"), nullable=True)
    status = Column(String(32), default="draft")  # draft, active, completed
    created_at = Column(DateTime, default=datetime.utcnow)
    scheduled_at = Column(DateTime, nullable=True)

    targets = relationship("Target", back_populates="campaign")


class Target(Base):
    __tablename__ = "targets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=False)
    name = Column(String(255), nullable=True)
    open_id = Column(String(128), nullable=True)
    tracking_id = Column(String(32), unique=True, default=generate_tracking_id)
    status = Column(String(32), default="pending")  # pending, clicked, submitted

    campaign = relationship("Campaign", back_populates="targets")
    click_events = relationship("ClickEvent", back_populates="target")
    submissions = relationship("Submission", back_populates="target")


class ClickEvent(Base):
    __tablename__ = "click_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    target_id = Column(Integer, ForeignKey("targets.id"), nullable=False)
    code = Column(String(128), nullable=True)
    user_info = Column(JSON, nullable=True)
    ip = Column(String(64), nullable=True)
    user_agent = Column(Text, nullable=True)
    captured_at = Column(DateTime, default=datetime.utcnow)

    target = relationship("Target", back_populates="click_events")


class Submission(Base):
    __tablename__ = "submissions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    target_id = Column(Integer, ForeignKey("targets.id"), nullable=False)
    form_data = Column(JSON, nullable=False)
    submitted_at = Column(DateTime, default=datetime.utcnow)

    target = relationship("Target", back_populates="submissions")


class Template(Base):
    __tablename__ = "templates"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    html_content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
