"""Company business logic."""

from sqlalchemy import func
from sqlmodel import Session, select

from app.modules.companies.models import Company


def normalize_name(name: str) -> str:
    """Collapse repeated whitespace: '  Foresea   SA ' -> 'Foresea SA'."""
    return " ".join(name.split())


def get_company_by_name(session: Session, name: str) -> Company | None:
    """Case-insensitive lookup (spec 4.1)."""
    target = normalize_name(name).lower()
    return session.exec(select(Company).where(func.lower(Company.name) == target)).first()


def get_or_create_company(session: Session, name: str) -> Company:
    """Return the existing company with this name, or create it."""
    clean = normalize_name(name)
    if not clean:
        raise ValueError("Company name must not be empty")
    company = get_company_by_name(session, clean)
    if company is None:
        company = Company(name=clean)
        session.add(company)
        session.flush()
    return company


def list_companies(session: Session) -> list[Company]:
    return list(session.exec(select(Company).order_by(func.lower(Company.name))).all())
