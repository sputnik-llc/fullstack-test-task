from asyncio import Runner
from contextlib import AsyncExitStack

from app.services.processor import FileProcessor


class Worker:
    def __init__(self, processor: FileProcessor, runner: Runner, resources: AsyncExitStack) -> None:
        self.processor = processor
        self.runner = runner
        self.resources = resources

    def process_file(self, file_id: str) -> None:
        self.runner.run(self.processor.process(file_id))

    def close(self) -> None:
        with self.runner:
            self.runner.run(self.resources.aclose())
