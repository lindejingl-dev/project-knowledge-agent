# 案例002：案例回读比较失败

## 现象
导入案例后，程序报“案例回读不一致：1”。

## 原因
get_case() 直接返回 sqlite3.Row。
预期数据是 dict，两种对象直接比较不相等。

## 修改
将 get_case() 最后的 return row 改为 return dict(row)。

## 复查
重新运行 python -m app.incident_store。
程序输出“通过：导入后全部字段回读一致”，退出码为0。

## 验证范围
确认本地案例导入与回读比较通过。
不代表案例检索和Agent功能已经验证。