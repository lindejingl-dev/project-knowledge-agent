from pathlib import Path
from langchain_text_splitters import RecursiveCharacterTextSplitter

def load_text(file_path:str|Path)->list[dict]:
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"文件不存在或不是普通文件:{path}")
    if path.suffix.lower() not in{".txt",".md"}:
        raise ValueError(f"只支持TXT和Markdown文件:{path.name}")
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        raise ValueError(f"文档没有有效文本:{path.name}")
    return [{
        "text":text,
        "resource":path.name,
        "page":None
    }]

def load_document(folder_path:str|Path)->list[dict]:
    folder = Path(folder_path)
    if not folder.is_dir():
        raise FileNotFoundError(f"资料目录不存在或不是目录：{folder}")
    documents = []
    for path in sorted(folder.iterdir()):
        if not path.is_file():
            continue
        if path.suffix.lower() not in {".md",".txt"}:
            continue
        documents.extend(load_text(path))
    if not documents:
        raise ValueError(f"目录中没有可读取的 TXT/Markdown文档:{folder}")
    return documents
# 清洗
def clean_text(text:str)->str:
    text = text.removeprefix("\ufeff")
    text = text.replace(
        "\r\n",
        "\n"
    ).replace(
        "\r",
        "\n"
    )
    text = text.strip("\n")
    if not text.strip():
        raise ValueError("清洗后文本没有有效内容")
    return text

def clean_document(documents:list[dict])->list[dict]:
    cleaned_documents = []
    for document in documents:
        cleaned_document ={
            **document,
            "text":clean_text(document["text"])
        }
        cleaned_documents.append(cleaned_document)
    return cleaned_documents

# 切割
def split_document(
        documents:list[dict],
        chunk_size:int =400,
        overlap:int=80
)->list[dict]:
    if type(chunk_size) is not int or chunk_size < 0:
        raise ValueError("chunk_size必须是大于0的整数")
    if type(overlap) is not int:
        raise ValueError("chunk_size必须是整数")
    if overlap <0 or overlap >=chunk_size:
        raise ValueError("overlap 必须满足 0 <= overlap < chunk_size")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=overlap,
        length_function=len,
        separators=[
            "\n\n",
            "\n",
            "。",
            "!",
            "?",
            "；",
            ",",
            " ",
            ""
        ],
        keep_separator=True,
        strip_whitespace=False,
        is_separator_regex=False
    )
    chunks =[]
    for document in documents:
        pieces = splitter.split_text(document["text"])
        for piece in pieces:
            if not piece.strip():
                continue
            chunks.append(
                {
                    **document,
                    "text":piece,
                    "chunk_id":len(chunks)+1
                }
            )
    return chunks

# 切割检测
def check_split_documents()->None:
    cases = [
        ("abc",["abc"]),
        ("ABCD",["ABCD"]),
        ("",[])
    ]
    for text,expected in cases:
        documents = [
            {
                "text":text,
                "resource":"check.txt",
                "page":None
            }
        ]
        chunks = split_document(
            documents,
            chunk_size=4,
            overlap=1,
        )
        actual = [chunk["text"] for chunk in chunks]
        assert actual == expected,(
            f"切块结果错误：输入={text!r},"
            f"预期={expected}，实际{actual},"
        )
    print("通过：短文本、等长文本和空文本")

    invalid_parameters = [
        (0,0),
        (4,-1),
        (4,4),
    ]
    for chunk_size,overlap in invalid_parameters:
        try:
            split_document(
                [{"text":"abc","resource":"check.txt","page":None}],
                chunk_size=chunk_size,
                overlap=overlap,
            )
        except ValueError:
            continue
        raise AttributeError(
            f"非法参数未拒绝："
            f"chunk_size={chunk_size},overlap={overlap}"
        )
    print("通过；非法切块参数")

def check_loading_and_sources()->None:
    project_root = Path(__file__).resolve().parents[1]

    check_dir = project_root/"reports"/"check_inputs"
    check_dir.mkdir(parents=True, exist_ok=True)
    empty_path =check_dir/"empty_for_check.txt"
    empty_path.write_text(" \n\t",encoding="utf-8")

    try:
        load_text(empty_path)
    except ValueError:
        print("通过：空白文件被拒绝")
    else:
        raise AttributeError("空白文件没有被拒绝")

    documents = [
        {
            "text": "ABCDEFGHIJ",
            "resource": "first.md",
            "page": None,
        },
        {
            "text": "1234567890",
            "resource": "second.md",
            "page": None,
        },
    ]
    chunks = split_document(
        documents,
        chunk_size=4,
        overlap=1,
    )
    assert len(chunks) ==6

    originals = {
        document["resource"]:document
        for document in documents
    }
    for number,chunk in enumerate(chunks,start=1):
        original = originals[chunk["resource"]]
        assert chunk["chunk_id"] == number,"文本编号不连续"
        assert chunk["page"]==original["page"],"页码没有正确保留"
        assert chunk["text"] in original["text"],"正文与来源不匹配"
        assert 0<len(chunk["text"])<=4,"文本长度不正确"

        assert chunks[0]["resource"] == "first.md"
        assert chunks[-1]["resource"] == "second.md"
    print("通过：多文档来源、页码、编号和长度检查")

if __name__ == "__main__":
    check_split_documents()
    check_loading_and_sources()
    sample_documents = [
        {
            "text":"ABCDEFGHIJ",
            "resource":"sample.txt",
            "page":None
        }
    ]
    sample_chunks = split_document(
        sample_documents,
        chunk_size = 4,
        overlap=1,
    )
    print(
        "切块示例：",
        [chunk["text"] for chunk in sample_chunks]
    )


    sample ="\ufeff\n第一行\r\n第二行\r第三行\n"
    print("清洗示例:",repr(clean_text(sample)))

    project_root = Path(__file__).resolve().parents[1]
    docs_dir = project_root/"data"/"docs"

    raw_documents = load_document(docs_dir)
    documents = clean_document(raw_documents)

    chunks =split_document(
        documents,
        chunk_size=400,
        overlap=80
    )

    print("文档数量:",len(documents))
    print("文本块数量：",len(chunks))

    for chunk in chunks:
        print("文本块编号：",chunk["chunk_id"])
        print("来源文件:",chunk["resource"])
        print("页码：",chunk["page"])
        print("文本块长度:",len(chunk["text"]))
        print("正文前80个字符：")
        print(chunk["text"][:80])