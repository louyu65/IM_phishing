import uuid
from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import relationship

from backend.database import Base


def generate_tracking_id():
    return uuid.uuid4().hex[:16]


class Campaign(Base):
    """演练任务 - 不再关联预分配目标"""
    __tablename__ = "campaigns"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(255), nullable=False)
    status = Column(String(32), default="active")  # active, completed
    created_at = Column(DateTime, default=datetime.utcnow)

    click_events = relationship("ClickEvent", back_populates="campaign")


class ClickEvent(Base):
    """点击记录 - 谁点抓谁，直接存储飞书用户信息"""
    __tablename__ = "click_events"

    id = Column(Integer, primary_key=True, autoincrement=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=False)
    tracking_id = Column(String(32), unique=True, default=generate_tracking_id)

    # 飞书获取的用户身份
    open_id = Column(String(128), nullable=True)
    name = Column(String(255), nullable=True)
    user_info = Column(JSON, nullable=True)

    # 请求信息
    code = Column(String(128), nullable=True)
    ip = Column(String(64), nullable=True)
    user_agent = Column(Text, nullable=True)
    captured_at = Column(DateTime, default=datetime.utcnow)

    campaign = relationship("Campaign", back_populates="click_events")
    submissions = relationship("Submission", back_populates="click_event")


class Submission(Base):
    """提交数据 - 关联到点击事件而非预分配目标"""
    __tablename__ = "submissions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    click_event_id = Column(Integer, ForeignKey("click_events.id"), nullable=False)
    form_data = Column(JSON, nullable=False)
    submitted_at = Column(DateTime, default=datetime.utcnow)

    click_event = relationship("ClickEvent", back_populates="submissions")
