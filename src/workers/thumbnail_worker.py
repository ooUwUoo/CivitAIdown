"""缩略图 Worker - 在后台线程下载并缓存模型预览图。

界面线程只负责在收到 finished 信号后创建 QPixmap 并 setPixmap，
网络请求与图片压缩全部在 Worker 线程执行。
"""

from __future__ import annotations

from src.core.logger import get_logger
from src.services.thumbnail_cache import ThumbnailCache
from src.workers.base_worker import BaseWorker

__all__ = ["ThumbnailWorker"]

_logger = get_logger(__name__)


class ThumbnailWorker(BaseWorker):
    """后台获取缩略图。

    result 为缩略图 JPEG 二进制数据（bytes），失败时为 None。
    """

    def __init__(self, model_id: int, image_idx: int, url: str) -> None:
        super().__init__()
        self._model_id = model_id
        self._image_idx = image_idx
        self._url = url

    def do_work(self) -> None:
        if self.is_cancelled():
            return

        cache = ThumbnailCache()
        try:
            data = cache.get_thumbnail_bytes(
                self._model_id, self._image_idx, self._url
            )
            if self.is_cancelled():
                return
            self.result = data
        except Exception:
            _logger.warning(
                "缩略图 Worker 执行失败: model_id=%d url=%s",
                self._model_id,
                self._url,
                exc_info=True,
            )
            self.result = None
        finally:
            cache.close()
