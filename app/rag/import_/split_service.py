import json
from pathlib import Path
from typing import Any
import re

from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.process.import_.agent import state
from app.process.import_.agent.state import ImportGraphState
from app.rag.import_.config import CHUNK_SIZE, CHUNK_OVERLAP, CHUNK_MIN, CHUNK_MAX_SIZE
from app.shared.runtime.logger import logger


# 1. 获取参数和校验
def validate_data_and_content(state: ImportGraphState) -> tuple[str, str, Path]:
    #           1.1 获取参数 md_content / md_path  / file_title
    md_content: str = state.get("md_content")
    md_path: str = state.get("md_path")
    file_title: str = state.get("file_title")
    #           1.2 非空校验 md_path为空不可以的!  file_title md_path读取 md_content  为空从md_path读取
    if not md_path:
        logger.error("md_path为空，业务无法继续，提前终止")
        raise ValueError("md_path为空，业务无法继续，提前终止")
    md_path_obj: Path = Path(md_path)
    if not md_path_obj.is_file():
        logger.error(f"{md_path}有值，但是没有真实的文件，业务无法继续，提前终止")
        raise FileNotFoundError(f"{md_path}有值，但是没有真实的文件，业务无法继续，提前终止")
    if not md_content:
        logger.warning(f"在state中没有获取到md_content的值，我们利用md_path再次读取 ")
        md_content: str = md_path_obj.read_text(encoding="utf-8")
        state["md_content"] = md_content
    if not file_title:
        logger.warning(f"在state中没有获取到file_title，我们利用md_path再次读取")
        file_title: str = md_path_obj.stem
        state["file_title"] = file_title

    #           1.3 统一换行符号  md_content = md_content.replace("\r\n", "\n").replace("\r", "\n")
    md_content: md_content.replace("\r\n", "\n").replace("\r", "\n")
    #           1.4 返回三个参数即可
    return md_content, file_title, md_path_obj


# 2. 根据语义文档的初次切割 [md-标题]
def split_document_by_title(md_content: str, file_title: str) -> list[dict[str, Any]]:
    #           [chunk{title,file_title,content}]
    #           核心: 按行处理 如果第一个标题,记录,标题下的每一行也记录[], 碰到第二个标题, 将第一个标题+行存储到列表!! 开始记录第二个标题...
    #           2.1 定义个chunks的列表 = []  目标: [chunk [标题+内容] , chunk  [标题+内容] , chunk  [标题+内容]]
    chunks: list[dict[str, Any]] = []
    #           2.2 定义一个当前的标题和当前标题的行存储数据  current_title:str  , current_lines:list[str]  , is_code:bool = False
    current_title: str | None = None  # 当前正在处理的title
    current_lines: list[str] = []  # 当前正在处理的标题对应行
    is_code: bool = False  # 是否在代码块中
    is_continue_title: bool = False  # 是否为连续标题
    #           2.3 md_content按行切割 md_content_lines:list[str] = split(\n)
    md_content_lines = md_content.split("\n")
    #           2.4 定义匹配标题的正则规则  可以使用空格开头,后面 1-6#,必须有一个空格,必须是有效标题 内容  r"^\s*#{1,6}\s.+"
    re_line_title = re.compile(r"^\s*#{1,6}\s.+")
    #           2.5 循环处理md切割的数据行 for 行 in md行列表
    for current_line in md_content_lines:
        #         额外判断空行
        current_line_stripped = current_line.strip()  # strip去掉当前行首尾的空白
        if not current_line_stripped:
            logger.debug(f"当前是{current_title}的空行，跳出处理")
            continue
        #           2.6 判断是否进入和跳出代码块 line.start_with("```" "~~~"):  is_code = not is_code
        if current_line_stripped.startswith("```") or current_line_stripped.strip("~~~"):
            is_code = not is_code
            current_lines.append(current_line_stripped)
            logger.debug(f"当前是{current_title}的代码块进入或者跳出行")
            continue
        #           2.7 如果是普通行 -> current_lines

        #           2.8 如果是标题行 & 不在代码块 -> current_title / current_linse  -> chunk {title,file_title,content ="\n",join(current_lines)} -> chunks
        #                          -> current_title -> 本次行  || current_linse = [标题行]
        # 当前不在代码块中并且覆盖标题的定义
        if not is_code and re_line_title.match(current_line_stripped):
            #            碰到新的标题
            #            当前current_title / current_lines已经变旧

            # 1.判断连续标题
            if is_continue_title:
                #     上一次内容存储的是标题！本次进入到了连续标题！连续标题
                #    current_lines =[#标题 #标题2]
                current_title = current_title + '\n' + current_line_stripped
                title_list: list[str] = current_title.split('\n')
                title_list.extend(current_lines[len(title_list) - 1:])
                current_lines = title_list
                current_lines.append(current_line_stripped)
                # current_title = #标题\n#标题2

                logger.debug(f"碰见连续标题，进行了标题和当前行泪人的累加")
            # 2.孤儿数据 current_title为空，current_lines有数据
            if not current_title and current_lines:
                # current_lines <- 累加  - 不结算
                # current_line_stripped 标题
                # 行行行 标题 行行行 -〉content ->长切割 -〉 标题 \n 行行行 == 标题\n 行行行
                temp_lines: list[str] = current_line_stripped
                temp_lines.extend(current_lines)
                current_lines = temp_lines

                current_title = current_line_stripped
                logger.debug(f"碰到了孤儿数据结算")
                continue
            # 3.正常标题和数据 正常 = 之前有标题 = 存储的不是都标题
            # 结算 第一个标题 / 空标题
            if current_lines:
                chunks.append(
                    {
                        "file_title": file_title,
                        "title": current_title,
                        "content": "\n".join(current_lines)
                    }
                )
            is_continue_title = True
            #    current_line_stripped -> 新的标题
            current_title = current_line_stripped  # 新的标题覆盖旧标题
            current_lines = [current_title]  # 新的行覆盖旧的行
        else:
            #             普通行
            is_continue_title = False
            current_lines.append(current_line_stripped)
            #           2.9 循环结束 最后结算一次!!!
        chunks.append(
            {
                "file_title": file_title,
                "title": current_title,
                "content": "\n".join(current_line)
            }
        )
    #           2.10 返回chunks可以了
    return chunks


def _too_long_split(chunk):
    sub_chunks: list[dict[str, Any]] = []

    # 1.数据的清洗和处理
    content: str = chunk.get("content")
    title: str = chunk.get("title")
    file_title: str = chunk.get("file_title")
    clean_content: str = content[len(title):]  # 1 就是\n "\n" = 1 r"\n" = 2
    sub_content_prefix = title + '\n'
    # 2.递归切割器
    splitter: RecursiveCharacterTextSplitter = RecursiveCharacterTextSplitter(
        separators=['\n\n', '\n', '。', ',', '？', '?', '!', '！', '、'],
        chunk_size=CHUNK_SIZE - len(sub_content_prefix),
        chunk_overlap=CHUNK_OVERLAP,
    )
    # 3.使用递归切割器切割
    for part, sub_content in enumerate(splitter.split_text(clean_content), start=1):
        sub_chunks.append({
            "parent_title": title,
            "title": f"{title}_{part}",
            "part": part,
            "file_title": file_title,
            "content": sub_content_prefix + '\n' + sub_content
        })
    logger.info(f"{title}标题对应切换，切成:{len(sub_chunks)}块")
    return sub_chunks


def _too_short_merge(refine_chunks):
    # 贪心算法
    """
       实现依据：1.前指针 长度小于400  2.前后都是同一个parent_title且不为空 3.合并长度小于1000
                                   -〉触发合并  前〈-- 前content + 后content
                                   -〉不触发合并 前-〉添加到一个列表中 后-〉前

    :param chunk:
    :return:
    """
    logger.info(f"进行短合并处理，进入的长度为{len(refine_chunks)}")
#     1.定一个装最终chunk的列表
    final_chunks: list[dict[str, Any]] = []
#     2.定义pre_chunk / base_chunk
    pre_chunk:dict[str, Any] | None = None
#     3.循环列表进行合并
    for next_chunk in refine_chunks:
        if not pre_chunk:
            # 空 -〉 第一次合并
            logger.debug(f"短合并第一次进入循环")
            pre_chunk = next_chunk
            continue
#         第二次开始判断是否需要合并 1.pre_chunk < 400 2.非空 同一个parent_title 3.合并长度小于1000
        pre_content: str = pre_chunk.get("content")
        if len(pre_content) < CHUNK_MIN:
#             可以进行合并
           logger.debug(f"{pre_chunk.get('title')}对应的内容content小于{CHUNK_MIN},可以继续坚持合并！")
           pre_parent_title: str = pre_chunk.get("parent_title")
           next_parent_title: str = next_chunk.get("parent_title")
           if pre_parent_title == (pre_parent_title == next_parent_title):
               logger.debug(f"{pre_chunk.get('title')}和next父标题相同，可以继续检查合并")
               next_content = next_chunk.get("content")
#              去掉 下一部分的前缀
               if len(pre_content+next_content[len(next_content):]) < CHUNK_MIN:
                   logger.debug(f"{pre_chunk.get('title')}和next合并后长度小于{CHUNK_MAX_SIZE},可以合并")
                   pre_chunk['content'] = pre_content+next_content[len(next_content):]
                   pre_chunk['part'] = next_chunk.get('part')
               else:
                   logger.debug(f"{pre_chunk.get('title')}和next合并后长度大于{CHUNK_MAX_SIZE},可以合并")
                   final_chunks.append(pre_chunk)
                   pre_chunk = next_chunk
           else:
                 logger.debug(f"{pre_chunk.get('title')}和next父标题不相同，不可以合并")
                 final_chunks.append(pre_chunk)
                 pre_chunk = next_chunk
        else :
            logger.debug(f"{pre_chunk.get('title')}对应的内容content大于{CHUNK_MIN},不可以合并！")
            final_chunks.append(pre_chunk)
            pre_chunk = next_chunk
    # 循环完毕
    # 可能1: 倒数第二个 pre 倒数第一个next 可以合并
    # 可能2: 倒数第二个 pre 倒数第一个next 不可以合并

    final_chunks.append(pre_chunk)
    logger.info(f"进行短合并处理，处理完毕的长度为{len(final_chunks)}")

    return final_chunks




# 3. 长切短合的函数处理 (精处理)
#            refine_split_or_merge_chunks(chunks) -> chunks [  { parent_title part -> 超长二次切割!! title file_title content 400 - 600 -  1000} ]
def refine_split_or_merge_chunks(chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    logger.info(f"进行精细切割或者合并的原数据长度:{len(chunks)}")

    # 标题
    #             内容                                                                chunk  parent_title = 原来的title   part =1  title=title_part  content=parent_title\n内容
    #             内容      -> chunks title = # 标题  content = # 标题 内容 内容 内容     chunk parent_title = 原来的title    part =2 title=title_part   content=parent_title\n内容
    #             内容                                                                chunk  parent_title = 原来的title   part =3 title=title_part  content=parent_title\n内容
    #            3.1 循环判断每个chunk的长度 大于 -> 600 -> 触发切割逻辑 _too_long_split(chunk:dict[str,Any]) -> list[dict[str,Any]]
    #                                     小于 -> 600 -> 当前标题的内容就是小于600 所谓了!  [语义优先]
    #                    chunks -> {>600} -> []  {<600}    -> 多几个chunk
    #     循环处理每个切块 〉600触发切割
    refine_chunks: list[dict[str, Any]] = []
    for chunk in chunks:
        if len(chunk.get("content")) > CHUNK_SIZE:
            # list[dict[str,Any]]
            logger.debug(f"{chunk.get('title')}对应的切块内容长度大于600，触发二次切割")
            refine_chunks.extend(_too_long_split(chunk))
        else:
            refine_chunks.append(chunk)
            logger.debug(f"{chunk.get('title')}对应的切块内容长度小于600，不触发二次切割")
    logger.info(f"进行精细切割过长的进行二次切割，处理后长度为:{len(refine_chunks)}")
    # 2.过短的内容进行合并处理
    refine_chunks = _too_short_merge(refine_chunks)
    logger.info(f"进行精细切割过短的进行同一个副标题的合并，处理后长度为:{len(refine_chunks)}")

    # 3.补全属性 parent_title part
    for chunk in refine_chunks:
        if "parent_title" not in chunk:
            chunk["parent_title"] = chunk.get('title')
        if "part" not in chunk:
            chunk["part"]
    return refine_chunks


#            3.2 检查是否小于400  小于 -> 400   同一个语义 parent_title   合并后小于1000 -> 合并 -> 少几个chunk
#            3.3 chunk - 没被切 也没有合并  parent_title =title part = 1 -> 默认补全
# 4.数据备份处理 chunk json
def backup_chunks(chunks: list[dict[str, Any]],md_path_obj:Path) :
#     1.获取目标地址 md同级 chunk.json
    chunk_json_obj:Path = md_path_obj.parent / 'chunks.json'
#     2.向指定的文件写入字符串
    chunk_json_obj.write_text(data=json.dumps(chunks, ensure_ascii=False, indent=4))
    logger.info(f"已经将chunks备份到{str(chunk_json_obj)}")

def split_document(state: ImportGraphState) -> ImportGraphState:
    """
    文档切分服务：
    1. 按标题层级做一级粗切
    2. 对超长文本做二次细切
    3. 构造 chunks 列表
    4. 回写 chunks
    """
    md_content, file_title, md_path_obj = validate_data_and_content(state)
    chunks:list[dict[str,Any]] = split_document_by_title(md_content,file_title)
    refine_chunks:list[dict[str,Any]] = refine_split_or_merge_chunks(chunks)
    backup_chunks(refine_chunks,md_path_obj)
    # 更新state
    state['chunks'] = refine_chunks
    return state
