from pathlib import Path

from app.process.import_.agent.state import ImportGraphState
from app.shared.runtime.logger import step_log


@step_log("resolve_input_file")
def resolve_input_file(state: ImportGraphState) -> ImportGraphState:
    """
    入口识别服务：
    1. 校验 local_file_path
    2. 识别文件类型（PDF / Markdown）
    3. 回写 is_pdf_read_enabled / is_md_read_enabled
    4. 回写 pdf_path / md_path / file_title
    """

    local_file_path: str = state.get("local_file_path")
    if not local_file_path:
        raise ValueError(f"local_file_path没有赋值，没有文件可以解析，业务无法继续进行，提前终止！")

    # 判断文件类型，后缀名（.md / .pdf）
    # md
    if local_file_path.lower().endswith(".pdf"):
        # 判断可以多写，但是这四个字段是核心
        state["md_path"] = local_file_path
        state["pdf_path"] = None
        state["is_md_read_enabled"] = True
        state["is_pdf_read_enabled"] = False
    #     pdf
    elif local_file_path.lower().endswith(".md"):
        state["md_path"] = None
        state["pdf_path"] = local_file_path
        state["is_md_read_enabled"] = False
        state["is_pdf_read_enabled"] = True
    else:
        state["md_path"] = None
        state["pdf_path"] = None
        state["is_md_read_enabled"] = False
        state["is_pdf_read_enabled"] = False
    # 7.local_file_path对应的文件名获取file_title
    # 思路：字符串处理思路-〉-〉路径思路 path.join(1,2,3) <-[pathlib Path]
    # 包裹成Path对象  1.Path()[相对]
    #               2.Path(__file__)[对象]  -〉当前文件的Path对象
    #               3.Path(地址) 对象的属性或者函数
    local_file_path: Path = Path(local_file_path)
    print(local_file_path,'Path处理的结果')
    file_title: str = local_file_path.stem

    # 更新state并返回即可
    state["file_title"] = file_title
    return state
