import copy
from typing import TypedDict
from typing import List


class ImportGraphState(TypedDict):
    """
    图的状态定义，包含所有节点产生和消费的数据字段。
    TypedDict 让我们在代码中能有自动补全和类型检查。
    使用字典式访问（如 state["task_id"]、state.get("chunks")）。
    """
    task_id: str

    # --- 流程控制标记 ---
    is_md_read_enabled: bool
    is_pdf_read_enabled: bool

    # --- 路径相关 ---
    local_dir: str  # 文件夹地址  (pdf -> md  -> 输出的文件夹地址)
    local_file_path: str  # 传入文件地址 不确定md pdf
    file_title: str
    pdf_path: str | None  # pdf地址 文件 <- local_file_path
    md_path: str | None  # md地址 文件 <- local_file_path

    # --- 内容数据 ---
    md_content: str
    chunks: list
    item_name: str

    # --- 数据库相关 ---
    embeddings_content: list


graph_default_state: ImportGraphState = {
    "task_id": "",
    "is_pdf_read_enabled": False,
    "is_md_read_enabled": False,
    "local_dir": "",
    "local_file_path": "",
    "pdf_path": "",
    "md_path": "",
    "file_title": "",
    "md_content": "",
    "chunks": [],
    "item_name": "",
    "embeddings_content": [],
}


def create_query_default_state(**kwargs) -> ImportGraphState:
    """
    创建对象可以修改参数
    :param kwargs: 传入:key 修改属性名 value 修改属性值 接收：字典{key:value,key:value}
    :return:
    """

    """
    深拷贝：创建对象，会复制对象的嵌套属性，适合集合或元祖这类的嵌套属性 全新的对象  = copy.deepcopy(对象)
    浅拷贝：创建对象，只会复制对象没有嵌套的属性，适合没有集合或者元祖这类没有嵌套属性 对象.copy() / copy.copy(对象)
    """

    state = copy.deepcopy(graph_default_state)
    state.update(kwargs)
    return state


#  创建一个默认对象
def get_default_state() -> ImportGraphState:
    state = copy.deepcopy(graph_default_state)
    return state
