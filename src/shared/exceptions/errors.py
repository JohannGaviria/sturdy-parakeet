class BaseDomainException(Exception):
    """Base exception for all exceptions raised."""

    pass


class UnsupportedMediaTypeException(BaseDomainException):
    """Exception raised when the request content type is not supported."""

    def __init__(self) -> None:
        super().__init__("Unsupported media type.")
