"""Профили Workspace, устанавливаемые через bootstrap."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Profile:
    """Описание профиля установки."""

    name: str
    description: str
    install_kb_templates: bool = False
    init_vault: bool = False
    agents: tuple[str, ...] | None = None


PROFILES: dict[str, Profile] = {
    "research": Profile(
        name="research",
        description="Toolkit Core, OpenCode Adapter и база знаний Research",
        install_kb_templates=True,
        init_vault=True,
        agents=("researcher",),
    ),
    "architecture": Profile(
        name="architecture",
        description="Toolkit Core, OpenCode Adapter и база знаний Architecture",
        install_kb_templates=True,
        init_vault=True,
        agents=("architect",),
    ),
    "development": Profile(
        name="development",
        description="Toolkit Core, OpenCode Adapter и база знаний Development",
        install_kb_templates=True,
        init_vault=True,
        agents=("developer",),
    ),
}

PROFILE_NAMES = tuple(PROFILES)


def get_profile(name: str) -> Profile:
    """Вернуть профиль по имени или сообщить об ошибке."""
    try:
        return PROFILES[name]
    except KeyError as exc:
        raise ValueError(f"Неизвестный профиль: {name}") from exc
