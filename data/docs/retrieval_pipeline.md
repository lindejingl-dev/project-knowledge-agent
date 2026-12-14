# 文档处理与向量检索

项目从 data/docs 目录的当前层读取TXT和Markdown文件，按文件名排序。原始资料字段为 text、resource、page；resource为文件名，TXT/Markdown的page为null。空白文件会被拒绝。

清洗会去除开头BOM、统一异常换行并拒绝无有效内容的文本。随后使用LangChain的RecursiveCharacterTextSplitter切块，当前配置为chunk_size=400、overlap=80。实际块长度和重叠由文本分隔位置决定。

每个文本块保留 text、resource、page，并分配本次建索引内唯一的 chunk_id。修改资料或重新切块后，chunk_id可能改变，原问题集的块编号标注需要重新核对。

Embedding使用BAAI/bge-small-zh-v1.5，已观察到输出维度为512、模型输入上限为512 Token。文档向量归一化，矩阵采用float32和连续内存，FAISS索引为IndexFlatIP。

同一服务进程启动时准备文档向量、索引和文本块并复用。每次提问重新编码当前问题。问题编码加检索说明，文档编码不加同一段问题检索说明。

查询返回相似度分数和索引位置；索引位置映射回原文本块，检索结果在块字段上增加score。实际检索条数受索引中文本块总数限制。相似度用于排序，不能直接当成答案正确概率。

更新本地资料后应重启服务重新建索引，并同步更新来源登记。历史问答中保存的引用正文仍代表当时的资料快照。
