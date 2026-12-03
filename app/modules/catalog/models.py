"""Lookup tables: job platforms and professional areas."""

from sqlmodel import Field, SQLModel


class Platform(SQLModel, table=True):
    __tablename__ = "platforms"

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(max_length=60, unique=True)
    url: str | None = Field(default=None, max_length=2048)


class Area(SQLModel, table=True):
    __tablename__ = "areas"

    id: int | None = Field(default=None, primary_key=True)
    name: str = Field(max_length=60, unique=True)
