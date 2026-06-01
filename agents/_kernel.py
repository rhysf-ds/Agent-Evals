from semantic_kernel import Kernel
from semantic_kernel.connectors.ai.anthropic import AnthropicChatCompletion

from config import Config


def create_kernel(config: Config) -> Kernel:
    kernel = Kernel()
    kernel.add_service(AnthropicChatCompletion(
        service_id="default",
        ai_model_id=config.claude_model,
        api_key=config.anthropic_api_key,
    ))
    return kernel
