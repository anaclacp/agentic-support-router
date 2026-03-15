"""Application configuration using pydantic-settings."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    groq_api_key: str
    model_name: str = "llama-3.3-70b-versatile"
    router_temperature: float = 0.1
    specialist_temperature: float = 0.3
    max_tool_iterations: int = 3
    routing_confidence_threshold: float = 0.6

    # -----------------------------------------------------------------------
    # Product identity — customise these for your own SaaS product
    # -----------------------------------------------------------------------
    product_name: str = "YourProduct"
    product_description: str = "a SaaS product"
    support_email: str = "support@yourproduct.com"
    sales_email: str = "sales@yourproduct.com"
    product_url: str = "https://yourproduct.com"

    model_config = {"env_file": ".env"}


def get_settings() -> Settings:
    """Return a fresh Settings instance.

    Returns:
        Settings: Application settings loaded from environment.
    """
    return Settings()
