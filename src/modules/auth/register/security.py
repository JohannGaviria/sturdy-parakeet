from argon2 import PasswordHasher


class PasswordHashSecurity:
    def __init__(
        self, time_cost: int = 3, memory_cost: int = 65536, parallelism: int = 4
    ) -> None:
        """Initialize the Argon2 password hasher with specific parameters.

        Args:
            time_cost (int): The number of iterations (default is 3).
            memory_cost (int): The amount of memory to use (default is 65536 KB).
            parallelism (int): The number of parallel threads to use (default is 4).
        """
        self._hasher = PasswordHasher(time_cost, memory_cost, parallelism)

    def hash(self, plain: str) -> str:
        """Hashes a plain-text password using the Argon2 algorithm.

        Args:
            plain (str): The plain-text password to be hashed.

        Returns:
            str: The hashed password.
        """
        return self._hasher.hash(plain)
