from fastapi import HTTPException


class AppError(HTTPException):
    def __init__(self, code: str, message: str, status: int = 400, *, retryable: bool = False):
        super().__init__(status, {"code": code, "message": message, "retryable": retryable})
