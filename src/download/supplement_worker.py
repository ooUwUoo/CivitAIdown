"""补充文件生成 Worker - 在后台线程执行资料包补充。

当检测到下载目录已存在相同模型文件，但缺少 metadata.json / HTML / preview 等
补充文件时，使用此 Worker 在后台调用 completion_callback（生成资料包），
避免阻塞主线程造成 UI 卡顿。
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from src.core.logger import get_logger
from src.download.models import DownloadTaskInfo
from src.workers.base_worker import BaseWorker

__all__ = ["SupplementWorker"]

_logger = get_logger(__name__)


class SupplementWorker(BaseWorker):
    """后台补充生成 Worker。

    输入：
    - task: 下载任务信息（save_path 指向已有模型文件）
    - supplement_callback: 执行补充生成的回调函数（通常是 DownloadCompleteService.on_download_completed）

    输出：
    - result: {"success": bool, "task_id": int}
    """

    def __init__(
        self,
        task: DownloadTaskInfo,
        supplement_callback: Callable[[DownloadTaskInfo], Any],
        parent=None,
        *,
        label: str = "补充生成",
    ) -> None:
        super().__init__(parent)
        self._task = task
        self._supplement_callback = supplement_callback
        self._label = label

    @property
    def task_id(self) -> int:
        """关联的任务 ID（主线程根据 error 信号定位任务）。"""
        return self._task.task_id

    def do_work(self) -> None:
        """在后台线程执行补充生成。"""
        task_id = self._task.task_id
        _logger.info("后台%s开始 task_id=%d", self._label, task_id)

        try:
            if self._supplement_callback is not None:
                success = bool(self._supplement_callback(self._task))
            else:
                success = False

            self.result = {"success": success, "task_id": task_id}
            _logger.info("后台%s完成 task_id=%d success=%s", self._label, task_id, success)
        except Exception:
            _logger.exception("后台%s失败 task_id=%d", self._label, task_id)
            # 补充失败不影响主下载任务，仍视为完成（模型文件已存在）
            self.result = {"success": False, "task_id": task_id}
