# 日志与排查入口

服务生命周期开始时调用setup_logging(PROJECT_ROOT / "logs")。项目使用名为app的父日志器，设置INFO级别、终端处理器和UTF-8文件处理器。日志文件为项目根目录下的 logs/app.log。

log_dir.mkdir(parents=True, exist_ok=True)负责创建目录；logging.FileHandler负责打开日志文件，文件不存在时创建。logging.getLogger("app")取得的是日志器，不负责创建app.log。

日志格式包含时间、级别、模块名和消息。app.main等子日志器的消息交由app日志器处理；重复初始化时检查已有处理器，避免重复添加。

当前已记录服务启动、资源准备完成时的chunk_count、服务关闭和资源清理。成功问答日志记录record_id、status、引用数量以及perf_counter测量的请求处理耗时。

logger.warning用于模型超时等已分类异常；logger.exception在处理内部异常时记录报错消息及异常堆栈。排查时应看Traceback末尾的异常类型和项目文件位置。

2026-12-09用户提供的真实日志中，记录13为answered、引用数2、本次处理耗时1.26秒。这是一次本地样例记录，不是平均耗时或性能保证。
