"""Ошибки базы знаний Toolkit."""

from __future__ import annotations


class KnowledgeBaseError(RuntimeError):
    """Базовая ошибка подсистемы базы знаний."""


class MetadataError(KnowledgeBaseError):
    """Некорректные метаданные заметки."""


class TaxonomyError(KnowledgeBaseError):
    """Некорректная таксономия."""


class SchemaVersionError(KnowledgeBaseError):
    """Несовместимая версия схемы SQLite."""


class VaultError(KnowledgeBaseError):
    """Ошибка структуры или инициализации Vault."""
