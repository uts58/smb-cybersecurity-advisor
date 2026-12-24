"""One shape for every error response: ``{"error": {"code": ..., "message": ...}}``.

Unexpected exceptions go to the log. The caller only learns that something failed.
"""

from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException


def _error(status: int, message: str, headers=None, **extra) -> JSONResponse:
    code = HTTPStatus(status).name.lower()
    return JSONResponse(
        {"error": {"code": code, "message": message, **extra}}, status, headers
    )


def _http_error(request: Request, exc: HTTPException) -> JSONResponse:
    return _error(exc.status_code, str(exc.detail), exc.headers)


def _invalid_request(request: Request, exc: RequestValidationError) -> JSONResponse:
    # FastAPI's default also echoes the rejected input, which may be private.
    fields = [
        {"field": ".".join(map(str, e["loc"])), "message": e["msg"]} for e in exc.errors()
    ]
    return _error(422, "The request is not valid.", fields=fields)


def _unexpected(request: Request, exc: Exception) -> JSONResponse:
    # Starlette raises the exception again after this, and the server logs it.
    return _error(500, "Something went wrong on our side.")


def add_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(HTTPException, _http_error)
    app.add_exception_handler(RequestValidationError, _invalid_request)
    app.add_exception_handler(Exception, _unexpected)
