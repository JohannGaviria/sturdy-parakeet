from src.shared.exceptions.errors import BaseDomainException


class UserAlreadyExistsException(BaseDomainException):
    """Exception raised when a user already exists."""

    def __init__(self) -> None:
        super().__init__("User already exists.")


class UserRepositoryException(BaseDomainException):
    """Exception raised when an error occurs while interacting with the user repository."""

    def __init__(self, error: str) -> None:
        self.error = error
        super().__init__("Error while interacting with the user repository.")
