import os
from math import isfinite
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def read_int(
    name: str,
    default: int,
    minimum: int,
    maximum: int | None = None,
) -> int:
    raw = os.getenv(name, str(default)).strip()

    try:
        value = int(raw)
    except ValueError as exc:
        raise RuntimeError(
            f"配置 {name} 必须是整数"
        ) from exc

    if value < minimum or (
        maximum is not None and value > maximum
    ):
        raise RuntimeError(
            f"配置 {name} 超出允许范围"
        )

    return value


def read_timeout() -> float:
    raw = os.getenv(
        "LLM_TIMEOUT_SECONDS",
        "60",
    ).strip()

    try:
        value = float(raw)
    except ValueError as exc:
        raise RuntimeError(
            "LLM_TIMEOUT_SECONDS 必须是正数"
        ) from exc

    if not isfinite(value) or value <= 0:
        raise RuntimeError(
            "LLM_TIMEOUT_SECONDS 必须是有限的正数"
        )

    return value


def read_path(name: str, default: str) -> Path:
    raw = os.getenv(name, default).strip()

    if not raw:
        raise RuntimeError(
            f"配置 {name} 不能为空"
        )

    path = Path(raw)

    if not path.is_absolute():
        path = PROJECT_ROOT / path

    return path.resolve()


DEEPSEEK_API_KEY = os.getenv(
    "DEEPSEEK_API_KEY",
    "",
).strip()

DEEPSEEK_BASE_URL = os.getenv(
    "DEEPSEEK_BASE_URL",
    "https://api.deepseek.com",
).strip()

DEEPSEEK_MODEL = os.getenv(
    "DEEPSEEK_MODEL",
    "deepseek-flash",
).strip()

if not DEEPSEEK_BASE_URL:
    raise RuntimeError(
        "DEEPSEEK_BASE_URL 不能为空"
    )

if not DEEPSEEK_MODEL:
    raise RuntimeError(
        "DEEPSEEK_MODEL 不能为空"
    )


LLM_TIMEOUT_SECONDS = read_timeout()

LLM_MAX_RETRIES = read_int(
    "LLM_MAX_RETRIES",
    1,
    minimum=0,
)

RAG_TOP_K = read_int(
    "RAG_TOP_K",
    3,
    minimum=1,
    maximum=10,
)

DOCS_DIR = read_path(
    "RAG_DOCS_DIR",
    "data/docs",
)

DB_PATH = read_path(
    "RAG_DB_PATH",
    "data/app.db",
)

AGENT_MAX_STEPS = read_int(
    "RAG_MAX_STEPS",
    6,
    minimum=1,
)
AGENT_MAX_TOOL_CALLS = read_int(
    "AGENT_MAX_TOOL_CALLS",
    8,
    minimum=1,
)
AGENT_RECOVERY_BUDGET = read_int(
    "AGENT_RECOVERY_BUDGET",
    1,
    minimum=0,
)

if __name__ == "__main__":
    print("项目根目录：", PROJECT_ROOT)
    print("资料目录：", DOCS_DIR)
    print("数据库路径：", DB_PATH)
    print("模型名称：", DEEPSEEK_MODEL)
    print("模型超时秒数：", LLM_TIMEOUT_SECONDS)
    print("网络重试次数：", LLM_MAX_RETRIES)
    print("默认检索条数：", RAG_TOP_K)
    print("API密钥已配置：", bool(DEEPSEEK_API_KEY))