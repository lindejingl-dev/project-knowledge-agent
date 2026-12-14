import json
from pathlib import Path
from app import config
from app.schemas import IncidentCase
import sqlite3
DB_PATH = config.DB_PATH
def load_cases(file_path:str|Path)->list[dict]:
    path=Path(file_path)
    raw = json.loads(
        path.read_text(encoding="utf-8-sig")
    )
    if not isinstance(raw, list):
        raise ValueError("案例文件的最外层必须是列表")
    cases=[]
    seen_ids = set()

    for position,item in enumerate(raw,start=1):
        try:
            case=IncidentCase.model_validate(item)
        except ValueError as e:
            raise ValueError(
                f"第{position}条案例校验失败:{e}"
            )from e
        if case.id in seen_ids:
            raise ValueError(
                f"案例编号重复:{case.id}"
            )
        seen_ids.add(case.id)
        cases.append(case.model_dump())
    return cases

def init_cases_db()->None:
    DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )
    connection = sqlite3.connect(DB_PATH)
    try:
        with connection:
            connection.execute(
                """
                    create table if not exists incident_cases (
                        id integer primary key check(id>0),
                        title text not null,
                        symptom TEXT NOT NULL,
                        environment TEXT NOT NULL,
                        cause TEXT NOT NULL,
                        resolution TEXT NOT NULL,
                        verification TEXT NOT NULL,
                        project_version TEXT NOT NULL,
                        source_ref TEXT NOT NULL,
                        case_kind TEXT NOT NULL check(
                            case_kind in (
                                            'actual_issue',
                                            'controlled_reproduction',
                                            'public_case'
                                         )
                                                     ),
                        is_verified integer NOT NULL check(
                                                          is_verified in (0,1)
                                                          )
                    )
                """
            )
    finally:
        connection.close()

def import_cases(file_path:str|Path)->int:
    cases = load_cases(file_path)
    init_cases_db()
    connection = sqlite3.connect(DB_PATH)
    try:
        with connection:
            connection.executemany(
                """
                INSERT INTO incident_cases (id,
                                            title,
                                            symptom,
                                            environment,
                                            cause,
                                            resolution,
                                            verification,
                                            project_version,
                                            source_ref,
                                            case_kind,
                                            is_verified)
                VALUES (:id,
                        :title,
                        :symptom,
                        :environment,
                        :cause,
                        :resolution,
                        :verification,
                        :project_version,
                        :source_ref,
                        :case_kind,
                        :is_verified) ON CONFLICT(id) DO
                UPDATE SET
                    title = excluded.title,
                    symptom = excluded.symptom,
                    environment = excluded.environment,
                    cause = excluded.cause,
                    resolution = excluded.resolution,
                    verification = excluded.verification,
                    project_version = excluded.project_version,
                    source_ref = excluded.source_ref,
                    case_kind = excluded.case_kind,
                    is_verified = excluded.is_verified
                """,
                cases,
            )
    finally:
        connection.close()
    return len(cases)

def get_case(case_id:int)->dict|None:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory=sqlite3.Row
    try:
        row = connection.execute(
            """
                select*from incident_cases where id =?
            """,
            (case_id,)
        ).fetchone()
    finally:
        connection.close()
    if row is None:
        return None
    return dict(row)

def get_verified_cases()->list[dict]:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory=sqlite3.Row
    try:
        rows = connection.execute(
            """
                select * from incident_cases where is_verified = 1 
                    order by id
            """
        ).fetchall()
    finally:
        connection.close()
    return [
        dict(row)
        for row in rows
    ]


def main():
    file_path = (
        config.PROJECT_ROOT/"data"/"cases.json"
    )
    expected_cases = load_cases(file_path)
    count =import_cases(file_path)
    print("数据库路径：",DB_PATH)
    print("本次导入案例数量：",count)
    for expected in expected_cases:
        actual = get_case(expected["id"])
        if actual != expected:
            raise RuntimeError(
                f"案例回读不一致:{expected['id']}"
            )

        print("\n案例编号：", actual["id"])
        print("标题：", actual["title"])
        print("案例类型：", actual["case_kind"])
        print("是否已核对：", actual["is_verified"])

    print("\n")
    verified_cases = get_verified_cases()
    print("已核对案例数量：", len(verified_cases))
    print(
        "可加入案例索引的编号：",
        [case["id"] for case in verified_cases],
    )

    print("\n通过：导入后全部字段回读一致")

if __name__ == "__main__":
    main()