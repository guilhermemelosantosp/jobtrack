"""Seed lookup tables (platforms and areas). Safe to run any number of times."""

import logging

from sqlmodel import Session, select

from app.core.db import get_engine
from app.core.logging import configure_logging
from app.modules.catalog.models import Area, Platform

logger = logging.getLogger("app.modules.catalog.seed")

PLATFORMS: list[tuple[str, str | None]] = [
    ("Gupy", "https://www.gupy.io"),
    ("LinkedIn", "https://www.linkedin.com/jobs"),
    ("Indeed", "https://br.indeed.com"),
    ("Catho", "https://www.catho.com.br"),
    ("InfoJobs", "https://www.infojobs.com.br"),
    ("Vagas.com", "https://www.vagas.com.br"),
    ("Glassdoor", "https://www.glassdoor.com.br"),
    ("Site da empresa", None),
    ("Indicação", None),
    ("E-mail", None),
    ("Outro", None),
]

AREAS: list[str] = [
    "Suporte Técnico",
    "Infraestrutura",
    "DevOps",
    "Linux/SysAdmin",
    "Cloud",
    "Redes",
    "Segurança da Informação",
    "Desenvolvimento",
    "Outro",
]


def seed_catalog(session: Session) -> dict[str, int]:
    """Insert missing platforms and areas. Returns how many rows were created."""
    existing_platforms = set(session.exec(select(Platform.name)).all())
    new_platforms = [
        Platform(name=name, url=url) for name, url in PLATFORMS if name not in existing_platforms
    ]

    existing_areas = set(session.exec(select(Area.name)).all())
    new_areas = [Area(name=name) for name in AREAS if name not in existing_areas]

    session.add_all([*new_platforms, *new_areas])
    session.commit()
    return {"platforms": len(new_platforms), "areas": len(new_areas)}


def main() -> None:
    configure_logging()
    with Session(get_engine()) as session:
        created = seed_catalog(session)
    logger.info("Catalog seed finished: %s", created)


if __name__ == "__main__":
    main()
