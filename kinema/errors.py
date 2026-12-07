"""Error types used across Kinema."""


class KinemaError(Exception):
    """Base class for every error Kinema reports to the user."""

    def __init__(self, message, line=None, column=None):
        self.message = message
        self.line = line
        self.column = column
        super().__init__(str(self))

    def __str__(self):
        if self.line is None:
            return self.message
        if self.column is None:
            return f"line {self.line}: {self.message}"
        return f"line {self.line}, column {self.column}: {self.message}"


class KinemaSyntaxError(KinemaError):
    """Raised when the program text breaks the rules of the language."""


class KinemaRuntimeError(KinemaError):
    """Raised when a valid program does something impossible while running,
    such as dividing by zero or moving the arm out of reach."""
