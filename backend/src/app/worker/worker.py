import asyncio

from app.db.database import Database
from app.services.processor import FileProcessor


class Worker:
    def __init__(self, database: Database, processor: FileProcessor) -> None:
        self.database = database
        self.processor = processor
        self.runner = asyncio.Runner()

    def process_file(self, file_id: str) -> None:
        self.runner.run(self.processor.process(file_id))

    def close(self) -> None:
        try:
            self.runner.run(self.database.close())
        finally:
            self.runner.close()
