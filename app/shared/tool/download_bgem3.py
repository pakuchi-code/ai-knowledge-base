"""
工具脚本，用于处理 download bgem3 相关的辅助任务。
"""
from modelscope.hub.snapshot_download import snapshot_download

# 下载模型到 ModelScope 默认缓存目录
model_dir = snapshot_download('BAAI/bge-m3')
print(f"模型已下载到: {model_dir}")