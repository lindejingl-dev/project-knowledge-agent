import json
import sqlite3

from app import config

DB_PATH = config.DB_PATH
#创建表
def init_db()->None:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute("""
            create table if not exists records (
                id integer primary key,
                question text not null,
                answer text not null,
                status text not null,
                citations_json text not null
            )
        """)
        conn.commit()
    finally:
        conn.close()
#保存结果数据
def save_record(question:str,result:dict)->int:
    """保存已通过校验的问答结果，提交成功返回记录编号。"""
    citations_json = json.dumps(
        result["citations"],
        ensure_ascii=False,
    )
    conn = sqlite3.connect(DB_PATH)
    try:
        cursor = conn.execute(
            """
            insert into records (question,answer,status,citations_json)
                values (?,?,?,?)
            """,
            (
                question,
                result["answer"],
                result["status"],
                citations_json,
            )
        )
        record_id = cursor.lastrowid
        if record_id is None:
            raise RuntimeError("没有取得新记录编号")
        conn.commit()
        return record_id
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
#查询数据
def get_record(record_id:int)->dict|None:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory=sqlite3.Row
    try:
        row = conn.execute(
            """
            select id ,question,answer,status,citations_json from records where id = ?
            """,
            (record_id,)
        ).fetchone()
    finally:
        conn.close()
    if row is None:
        return None
    return {
        "id":row["id"],
        "question":row["question"],
        "answer":row["answer"],
        "status":row["status"],
        "citations": json.loads(row["citations_json"]),
    }
