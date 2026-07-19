

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    DECIMAL,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class DimProject(Base):
    __tablename__ = "dim_project"
    __table_args__ = {"schema": "epc_dw"}

    project_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_name: Mapped[str] = mapped_column(String(255), nullable=False)
    project_code: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    contractor: Mapped[str | None] = mapped_column(String(255))
    owner: Mapped[str | None] = mapped_column(String(255))
    location: Mapped[str | None] = mapped_column(String(255))
    start_date: Mapped[date | None] = mapped_column(Date)
    end_date: Mapped[date | None] = mapped_column(Date)
    status: Mapped[str | None] = mapped_column(String(50), default="Active")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    progress_records: Mapped[list["FactProgress"]] = relationship(back_populates="project")


class DimDiscipline(Base):
    __tablename__ = "dim_discipline"
    __table_args__ = {"schema": "epc_dw"}

    discipline_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    discipline_name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    discipline_code: Mapped[str] = mapped_column(String(20), nullable=False, unique=True)
    category: Mapped[str | None] = mapped_column(String(50))
    sort_order: Mapped[int | None] = mapped_column(Integer, default=0)

    progress_records: Mapped[list["FactProgress"]] = relationship(back_populates="discipline")


class DimCalendar(Base):
    __tablename__ = "dim_calendar"
    __table_args__ = {"schema": "epc_dw"}

    date_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    date: Mapped[date] = mapped_column(Date, nullable=False, unique=True)
    week: Mapped[int] = mapped_column(Integer, nullable=False)
    week_label: Mapped[str] = mapped_column(String(20), nullable=False)
    month: Mapped[int] = mapped_column(Integer, nullable=False)
    month_name: Mapped[str] = mapped_column(String(20), nullable=False)
    quarter: Mapped[int] = mapped_column(Integer, nullable=False)
    quarter_label: Mapped[str] = mapped_column(String(10), nullable=False)
    year: Mapped[int] = mapped_column(Integer, nullable=False)
    day_of_week: Mapped[int] = mapped_column(Integer, nullable=False)
    is_weekend: Mapped[bool | None] = mapped_column(Boolean, default=False)
    fiscal_year: Mapped[int | None] = mapped_column(Integer)

    progress_records: Mapped[list["FactProgress"]] = relationship(back_populates="calendar")


class FactProgress(Base):
    __tablename__ = "fact_progress"
    __table_args__ = (
        UniqueConstraint("project_id", "discipline_id", "report_week", "report_year", name="uq_progress"),
        {"schema": "epc_dw"},
    )

    progress_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    project_id: Mapped[int] = mapped_column(Integer, ForeignKey("epc_dw.dim_project.project_id", ondelete="CASCADE"), nullable=False)
    discipline_id: Mapped[int] = mapped_column(Integer, ForeignKey("epc_dw.dim_discipline.discipline_id", ondelete="CASCADE"), nullable=False)
    date_id: Mapped[int] = mapped_column(Integer, ForeignKey("epc_dw.dim_calendar.date_id", ondelete="CASCADE"), nullable=False)
    report_week: Mapped[int] = mapped_column(Integer, nullable=False)
    report_year: Mapped[int] = mapped_column(Integer, nullable=False)
    weight_factor: Mapped[float] = mapped_column(DECIMAL(5, 4), default=0)
    plan: Mapped[float] = mapped_column(DECIMAL(8, 4), default=0)
    recovery: Mapped[float] = mapped_column(DECIMAL(8, 4), default=0)
    actual: Mapped[float] = mapped_column(DECIMAL(8, 4), default=0)
    variance: Mapped[float] = mapped_column(DECIMAL(8, 4), default=0)
    cumulative_plan: Mapped[float] = mapped_column(DECIMAL(8, 4), default=0)
    cumulative_recovery: Mapped[float] = mapped_column(DECIMAL(8, 4), default=0)
    cumulative_actual: Mapped[float] = mapped_column(DECIMAL(8, 4), default=0)
    cumulative_variance: Mapped[float] = mapped_column(DECIMAL(8, 4), default=0)
    spi: Mapped[float] = mapped_column(DECIMAL(8, 4), default=0)
    traffic_light: Mapped[str | None] = mapped_column(String(10))
    status: Mapped[str | None] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    project: Mapped[DimProject] = relationship(back_populates="progress_records")
    discipline: Mapped[DimDiscipline] = relationship(back_populates="progress_records")
    calendar: Mapped[DimCalendar] = relationship(back_populates="progress_records")
