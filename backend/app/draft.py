"""暂存：把正在编辑的内容存到服务器，只保留最新一份。

和历史（history.py）的区别：
- 不留版本，每次覆盖，永远只有最新一份；
- 不绑设备——暂存的是「手上的活儿」，换个浏览器打开还能接着改；
- 不记发送行为，纯编辑态，所以不参与版本列表展示。
前端在内容变更时自动覆盖写入，误关页面也能捡回来。
"""

import json
import os
import threading
from datetime import datetime
from typing import Any, Dict, Optional

DATA_DIR = os.environ.get("EPD_DATA_DIR", "/data")
DRAFT_FILE = os.path.join(DATA_DIR, "draft.json")

_lock = threading.Lock()

FIELDS = (
    "template",          # 模板 name，如 "homework"；空串表示空白画布
    "template_display",  # 模板中文名，日志和提示用
    "vars",              # 模板变量表
    "canvas_size",
    "color_mode",
)


def _ensure_file() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(DRAFT_FILE):
        with open(DRAFT_FILE, "w", encoding="utf-8") as f:
            json.dump({"draft": None}, f, ensure_ascii=False, indent=2)


def _read() -> Dict[str, Any]:
    _ensure_file()
    try:
        with open(DRAFT_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (json.JSONDecodeError, OSError):
        return {"draft": None}
    if not isinstance(data, dict):
        return {"draft": None}
    return data


def _write(data: Dict[str, Any]) -> None:
    _ensure_file()
    tmp = DRAFT_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, DRAFT_FILE)


def get_draft() -> Optional[Dict[str, Any]]:
    draft = _read().get("draft")
    return draft if isinstance(draft, dict) else None


def save_draft(payload: Dict[str, Any]) -> Dict[str, Any]:
    """整份覆盖，只留最新版本。"""
    draft = {k: payload[k] for k in FIELDS if k in payload and payload[k] is not None}
    if not isinstance(draft.get("vars"), dict):
        draft["vars"] = {}
    draft["updated_at"] = datetime.now().isoformat(timespec="seconds")
    with _lock:
        _write({"draft": draft})
    return draft


def clear_draft() -> bool:
    """清空暂存，返回是否真的删掉了东西。"""
    with _lock:
        had = get_draft() is not None
        if had:
            _write({"draft": None})
    return had
