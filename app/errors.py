"""统一错误体（契约 §1.6）：code + message + detail + request_id。"""
from fastapi import Request
from fastapi.responses import JSONResponse

# code -> (HTTP, 默认 message)
ERROR_TABLE = {
    "VALIDATION_ERROR": (422, "入参类型/取值不合法"),
    "EMPTY_FILE": (400, "上传文件为空"),
    "BAD_FILE_TYPE": (400, "不是支持的文件类型"),
    "FILE_TOO_LARGE": (413, "文件超过大小上限"),
    "MISSING_COLUMN": (400, "缺少必需列"),
    "UNKNOWN_CALIBER": (422, "口径 id 不存在"),
    "UNKNOWN_TEMPLATE": (422, "模板 id 不存在"),
    "NO_KNOWLEDGE_BASE": (503, "知识库未就绪"),
    "MODEL_TIMEOUT": (504, "模型超时"),
    "MODEL_ERROR": (502, "模型返回异常"),
    "NOT_FOUND": (404, "路径不存在"),
    "FORBIDDEN": (403, "越权"),
    "INTERNAL_ERROR": (500, "未预期异常"),
}


def request_id(request: Request | None) -> str:
    if request is None:
        return "-"
    rid = getattr(request.state, "request_id", None)
    return rid or request.headers.get("X-Request-Id", "-")


class ApiError(Exception):
    def __init__(self, code: str, message: str | None = None, detail=None):
        self.code = code
        self.http, default_msg = ERROR_TABLE.get(code, (500, "未预期异常"))
        self.message = message or default_msg
        self.detail = detail
        super().__init__(self.message)

    def to_response(self, request: Request | None = None) -> JSONResponse:
        body = {
            "code": self.code,
            "message": self.message,
            "detail": self.detail,
            "request_id": request_id(request),
        }
        return JSONResponse(status_code=self.http, content=body)
