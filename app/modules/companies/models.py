"""Companies the user applied to."""

import sqlalchemy as sa
from sqlmodel import Field, SQLModel


class Company(SQLModel, table=True):
    __tablename__ = "companies"

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(max_length=120)
    website: str | None = Field(default=None, max_length=2048)
    sector: str | None = Field(default=None, max_length=80)
    notes: str | None = Field(default=None, sa_type=sa.Text)


# Business rule (spec 4.1): company names are unique, case-insensitive.
sa.Index("uq_companies_name_lower", sa.func.lower(Company.name), unique=True)
