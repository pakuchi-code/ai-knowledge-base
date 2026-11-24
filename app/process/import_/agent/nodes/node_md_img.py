from app.shared.runtime.logger import node_log
from app.process.import_.agent.state import ImportGraphState
from app.rag.import_.markdown_image_service import enrich_markdown_images

@node_log("node_md_img")
def node_md_img(state: ImportGraphState) -> ImportGraphState:
    """
    节点: 图片处理 (node_md_img)
    为什么叫这个名字: 处理 Markdown 中的图片资源 (Image)。
    """
    state = enrich_markdown_images(state)
    return state