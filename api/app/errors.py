from fastapi import HTTPException


class ApiError(HTTPException):
    """Ошибка API."""

    def __init__(self, status_code: int, detail: str, code: str):
        super().__init__(status_code=status_code, detail=detail)
        self.code = code
