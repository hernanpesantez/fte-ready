"""Send one message to the model deployment and return its text reply."""

from openai import AsyncOpenAI

from api.services.openai_errors import translate_error


class ChatService:
    def __init__(self, client: AsyncOpenAI, deployment: str, max_output_tokens: int) -> None:
        self._client = client
        self._deployment = deployment
        self._max_output_tokens = max_output_tokens

    async def reply(self, message: str) -> str:
        try:
            response = await self._client.responses.create(
                model=self._deployment,  # the deployment name, not the model name
                input=message,
                max_output_tokens=self._max_output_tokens,
                # Stateless endpoint: don't keep the conversation on the service side.
                store=False,
            )
        except Exception as exc:
            error = translate_error(exc)
            if error is None:
                raise
            raise error from exc

        return response.output_text
