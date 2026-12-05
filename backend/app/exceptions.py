class ApplicationError(Exception):
    """Base class for expected application-level failures."""


    # Website-related exceptions

class WebsiteInputError(ApplicationError):
    """The supplied URL violates application URL validation rules."""


class WebsiteContentError(ApplicationError):
    """The website does not provide usable HTML or readable content."""


class WebsiteFetchError(ApplicationError):
    """The remote website could not be fetched successfully."""


class WebsiteTimeoutError(ApplicationError):
    """The remote website did not respond within the allowed time."""


    # LLM-related exceptions

class LLMConfigurationError(ApplicationError):
    """The LLM provider or model configuration is invalid."""


class LLMProviderError(ApplicationError):
    """The external LLM provider failed to process the request."""


class LLMOutputError(ApplicationError):
    """The LLM returned output that could not be processed."""