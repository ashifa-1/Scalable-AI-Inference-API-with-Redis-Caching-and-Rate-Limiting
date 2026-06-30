import asyncio
from transformers import pipeline
from src.config import settings

class SentimentModelService:
    def __init__(self):
        self.classifier = None
        self._lock = asyncio.Lock()

    async def load_model(self) -> None:
        """Loads the model weights in a separate thread to keep startup responsive."""
        async with self._lock:
            if self.classifier is not None:
                return

            loop = asyncio.get_running_loop()
            
            def _load():
                return pipeline("sentiment-analysis", model=settings.MODEL_NAME)

            self.classifier = await loop.run_in_executor(None, _load)

    async def predict(self, text: str) -> dict:
        """Runs sentiment analysis inference on the text in a worker thread."""
        if self.classifier is None:
            await self.load_model()

        loop = asyncio.get_running_loop()
        # pipeline is a callable object, so we pass it directly to the executor along with the text arg
        results = await loop.run_in_executor(None, self.classifier, text)
        if not results:
            raise ValueError("Empty response from inference model")
        return results[0]

model_service = SentimentModelService()
