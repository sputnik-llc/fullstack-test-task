from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession


class BaseService(ABC):
    """Base class for all application services."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    @abstractmethod
    async def execute(self, *args: Any, **kwargs: Any) -> Any:
        """Run the business operation."""
        raise NotImplementedError
