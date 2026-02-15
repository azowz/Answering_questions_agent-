import time
import functools
from google.api_core.exceptions import ResourceExhausted, ServiceUnavailable
from utils.logger import setup_logger

logger = setup_logger(__name__)


def gemini_retry(max_retries=5, initial_delay=2.0, backoff_factor=2.0):
    """
    Decorator to retry functions on Gemini 429 ResourceExhausted errors.
    Implements exponential backoff.
    """

    def decorator(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            delay = initial_delay
            last_exception = None

            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except (ResourceExhausted, ServiceUnavailable) as e:
                    last_exception = e
                    if attempt == max_retries:
                        logger.error(
                            f"Max retries ({max_retries}) reached for {func.__name__}. Error: {e}"
                        )
                        raise e

                    wait_time = delay * (backoff_factor**attempt)
                    logger.warning(
                        f"Gemini Rate Limit (429) in {func.__name__}. Retrying in {wait_time:.1f}s... (Attempt {attempt + 1}/{max_retries})"
                    )
                    time.sleep(wait_time)
                except Exception as e:
                    # For other errors, check if string representation contains 429
                    # sometimes errors come wrapper in other exceptions
                    if "429" in str(e) or "Resource exhausted" in str(e):
                        last_exception = e
                        if attempt == max_retries:
                            logger.error(
                                f"Max retries ({max_retries}) reached for {func.__name__}. Error: {e}"
                            )
                            raise e

                        wait_time = delay * (backoff_factor**attempt)
                        logger.warning(
                            f"Gemini Rate Limit (429) in {func.__name__}. Retrying in {wait_time:.1f}s... (Attempt {attempt + 1}/{max_retries})"
                        )
                        time.sleep(wait_time)
                    else:
                        raise e
            raise last_exception

        return wrapper

    return decorator
