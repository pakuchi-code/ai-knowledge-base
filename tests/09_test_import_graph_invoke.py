# 测试导入流程执行过程

# 单个 -> nodes -> state
# 整体 -> 图 -> state
# graph  invoke -> 日志 /  [ stream ]
# state  -> graph - invoke -> 日志 -> milvus | output可视化文件
# 期待没有bug amen

import os
from unittest.mock import patch

if __name__ == "__main__":
    os.environ.setdefault("LOG_CONSOLE_LEVEL", "DEBUG")

# state | graph_app
from app.process.import_.agent.state import create_query_default_state,ImportGraphState
from app.process.import_.agent.main_graph import import_graph_app
from app.shared.runtime.logger import logger,PROJECT_ROOT
from app.rag.import_ import enrich_markdown_images as image_service
from app.shared.config.minio_config import minio_config
from pathlib import Path
import uuid
import json


def extract_sample_images(images_dir, markdown):
    images = extract_images(images_dir, markdown)
    sample = images[:3]
    logger.info("本次测试处理 {}/{} 张图片", len(sample), len(images))
    return sample


extract_images = image_service.extract_image_context_info
TEST_MINIO = {
    "endpoint": "127.0.0.1:9000",
    "bucket_name": "enterprise-rag-local-test",
    "minio_secure": False,
}


def prepare_test_bucket():
    gateway = image_service.minio_gateway
    client = gateway.client()
    if not client.bucket_exists(gateway.bucket_name):
        client.make_bucket(gateway.bucket_name)
    logger.info("本地 MinIO 已就绪，测试桶 {}", gateway.bucket_name)

if __name__ == "__main__":
    local_file_path_obj:Path =PROJECT_ROOT / "doc" / "hak180使用说明书.pdf"
    local_dir_obj:Path = PROJECT_ROOT / "output"

    if not local_file_path_obj.is_file():
        raise FileNotFoundError(local_file_path_obj)

    # 1.创建state
    state:ImportGraphState = create_query_default_state(
        # local_file_path:str
        local_file_path = str(local_file_path_obj),
        local_dir = str(local_dir_obj),
        # task_id:str
        task_id = str(uuid.uuid4())
    )
    logger.info(f"开始流程测试,测试数据:{json.dumps(state,indent=4,ensure_ascii=False)}")
    # 2.执行图对象
    try:
        # 开启
        with (
            patch.multiple(minio_config, **TEST_MINIO),
            patch.object(image_service, "extract_image_context_info", extract_sample_images),
        ):
            prepare_test_bucket()
            result: ImportGraphState = import_graph_app.invoke(state)
        # 完成
    except Exception as e:
        # 失败
        logger.error("导入流程测试失败（{}）", type(e).__name__)
        raise

    # 3.输出最终结果
    chunks = result.get("chunks", [])
    if not chunks or any(chunk.get("chunk_id") is None for chunk in chunks):
        raise RuntimeError("导入流程结束，但未得到已入库的切片")
    logger.info("测试流程结束，已入库 {} 个切片", len(chunks))
