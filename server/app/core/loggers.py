import gzip
import logging
import os
import shutil
from datetime import datetime, time, timedelta
from logging.handlers import TimedRotatingFileHandler
from sys import stdout
from typing import ClassVar

from .config import settings
from .timezone import TIMEZONE


class KSTFormatter(logging.Formatter):
    """
    로그 시각을 실행 환경의 로컬 시간대가 아닌 서비스 시간대(KST)로 기록하는 포맷터
    """

    def formatTime(self, record: logging.LogRecord, datefmt: str | None = None) -> str:
        dt = datetime.fromtimestamp(record.created, TIMEZONE)
        return dt.strftime(datefmt or "%Y-%m-%d %H:%M:%S")


class KSTTimedRotatingFileHandler(TimedRotatingFileHandler):
    """
    서비스 시간대(KST)의 자정마다 로그 파일을 교체하는 핸들러.

    기본 `TimedRotatingFileHandler`는 실행 환경의 로컬 시간대(또는 UTC)를 기준으로 자정과 백업 파일 이름을 정하므로,
    컨테이너(UTC)에서는 KST 오전 9시에 파일이 바뀌고 이름의 날짜도 하루씩 어긋납니다.
    """

    def __init__(self, filename: str, *, backup_count: int, encoding: str, delay: bool):
        super().__init__(
            filename,
            when="midnight",
            interval=1,
            backupCount=backup_count,
            encoding=encoding,
            delay=delay,
        )
        # 지난 로그는 gzip으로 압축해 `{이름}.log.YYYY-MM-DD.gz`로 보관합니다.
        # namer를 지정하면 기본 getFilesToDelete도 같은 이름 규칙으로 오래된 백업을 찾아 지웁니다.
        self.namer = self._gzip_namer
        self.rotator = self._gzip_rotator

    @staticmethod
    def _gzip_namer(default_name: str) -> str:
        return f"{default_name}.gz"

    @staticmethod
    def _gzip_rotator(source: str, dest: str):
        """교체할 로그 파일을 gzip으로 압축해 `dest`에 저장하고 원본을 지웁니다."""
        if not os.path.exists(source):
            return
        with open(source, "rb") as src, gzip.open(dest, "wb") as dst:
            shutil.copyfileobj(src, dst)
        os.remove(source)

    def computeRollover(self, currentTime: int) -> int:
        """`currentTime` 다음에 오는 KST 자정의 timestamp를 반환합니다."""
        today = datetime.fromtimestamp(currentTime, TIMEZONE).date()
        return int(datetime.combine(today + timedelta(days=1), time.min, tzinfo=TIMEZONE).timestamp())

    def doRollover(self):
        """현재 로그 파일에 교체 직전 구간이 시작된 날짜(KST)를 붙여 보관하고, 새 파일로 바꿉니다."""
        period_start = datetime.fromtimestamp(self.rolloverAt - self.interval, TIMEZONE)
        dfn = self.rotation_filename(f"{self.baseFilename}.{period_start.strftime(self.suffix)}")

        # 같은 이름의 백업이 이미 있으면 다른 프로세스가 교체한 것이므로 파일은 그대로 둡니다.
        if not os.path.exists(dfn):
            if self.stream:
                self.stream.close()
                self.stream = None
            self.rotate(self.baseFilename, dfn)
            if self.backupCount > 0:
                for s in self.getFilesToDelete():
                    os.remove(s)
            if not self.delay:
                self.stream = self._open()

        self.rolloverAt = self.computeRollover(int(datetime.now(TIMEZONE).timestamp()))


class CustomFormatter(logging.Formatter):
    """
    로그 레벨과 필드에 따라 색상을 다르게 출력하고,
    고정 너비를 사용하여 가독성을 높인 포맷터 (콘솔용)
    """

    grey = "\x1b[38;20m"
    green = "\x1b[32;20m"
    yellow = "\x1b[33;20m"
    red = "\x1b[31;20m"
    bold_red = "\x1b[31;1m"
    blue = "\x1b[34;20m"
    cyan = "\x1b[36;20m"
    reset = "\x1b[0m"

    date_fmt = "%Y-%m-%d %H:%M:%S"

    def format(self, record):
        # 레벨별 색상 설정
        level_color = self.grey
        if record.levelno == logging.DEBUG:
            level_color = self.grey
        elif record.levelno == logging.INFO:
            level_color = self.green
        elif record.levelno == logging.WARNING:
            level_color = self.yellow
        elif record.levelno == logging.ERROR:
            level_color = self.red
        elif record.levelno == logging.CRITICAL:
            level_color = self.bold_red

        log_fmt = (
            f"%(asctime)s | {level_color}%(levelname)-8s{self.reset} | {self.cyan}%(name)-30s{self.reset} | %(message)s"
        )

        formatter = KSTFormatter(log_fmt, datefmt=self.date_fmt)
        return formatter.format(record)


LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)-40s | %(message)s"
LOG_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

LOG_RETENTION_DAYS: dict[str, int] = {
    "service": 90,
    "error": 90,
    "access": 14,
    "server": 14,
}
"""
로그 파일별 보관 기간(일). 지난 로그는 하루에 하나씩 압축되어 이 개수만큼 남고, 오래된 것부터 지워집니다.

- service: 포인트 · 게시글 · 노래방 등 데이터 변경 기록 (분석의 중심이라 오래 보관)
- error: 모든 로거의 WARNING 이상 (장애 분석용)
- access: API 요청 기록 (양이 많음)
- server: 서버 시작 · 종료, DB · Redis 연결 등 시스템 이벤트
"""

ERROR_LOG_FILE = "error"
"""모든 로거의 WARNING 이상을 함께 모으는 파일"""

HEALTH_CHECK_PATH = "/health"
"""상태 확인 엔드포인트 경로. 정상(200) 응답은 access 로그에 남기지 않습니다."""


class HealthCheckAccessFilter(logging.Filter):
    """
    `uvicorn.access` 로그에서 정상(200)인 상태 확인 요청을 제외하는 필터.

    Docker healthcheck 등이 주기적으로 호출해 access 로그가 쌓이는 것을 막고, 실패(503)한 요청은 그대로 남깁니다.
    uvicorn은 access 로그의 `args`를 `(client_addr, method, path, http_version, status_code)` 순서로 넘깁니다.
    """

    def filter(self, record: logging.LogRecord) -> bool:
        args = record.args
        if not isinstance(args, tuple) or len(args) != 5:
            return True
        path, status_code = args[2], args[4]
        return not (isinstance(path, str) and path.split("?", 1)[0] == HEALTH_CHECK_PATH and status_code == 200)


class LoggerCore:
    instance = None
    initialized = False
    LOG_DIR = "logs"

    # 로거 캐싱을 위한 딕셔너리
    _loggers: ClassVar[dict[str, logging.Logger]] = {}
    _file_handlers: ClassVar[dict[str, logging.Handler]] = {}

    # 로거
    global_: logging.Logger = ...
    redis: logging.Logger = ...
    database: logging.Logger = ...
    service: logging.Logger = ...
    service_point: logging.Logger = ...
    service_post: logging.Logger = ...
    service_karaoke: logging.Logger = ...
    service_sticker: logging.Logger = ...
    service_notification: logging.Logger = ...
    service_meal: logging.Logger = ...
    service_event: logging.Logger = ...
    service_auction: logging.Logger = ...

    def __new__(cls, *args, **kwargs):
        if cls.instance is None:
            cls.instance = super().__new__(cls)
        return cls.instance

    def __init__(self):
        cls = type(self)
        if cls.initialized:
            return

        if not os.path.exists(cls.LOG_DIR):
            os.makedirs(cls.LOG_DIR, exist_ok=True)

        for logger_name in ["uvicorn", "uvicorn.error", "fastapi"]:
            self.get_logger(logger_name, filename="server", debug=settings.debug)
        access_logger = self.get_logger("uvicorn.access", filename="access", debug=settings.debug)
        access_logger.addFilter(HealthCheckAccessFilter())

        # sqlalchemy.engine은 INFO부터 실행한 SQL을 모두 남기므로, DATABASE_DEBUG가 꺼져 있으면 WARNING부터만 기록합니다.
        self.get_logger(
            "sqlalchemy.engine",
            filename="server",
            debug=settings.database_debug,
            default_level=logging.WARNING,
        )
        self.get_logger("sqlalchemy.pool", filename="server", debug=settings.database_debug)

        cls.global_ = self.get_logger("global", filename="server", debug=settings.debug)
        cls.redis = self.get_logger("redis", filename="server", debug=settings.debug)
        cls.database = self.get_logger("database", filename="server", debug=settings.debug)

        cls.service = self.get_logger("service", filename="service", debug=settings.debug)
        cls.service_point = self.get_logger("service.point", filename="service", debug=settings.debug)
        cls.service_post = self.get_logger("service.post", filename="service", debug=settings.debug)
        cls.service_karaoke = self.get_logger("service.karaoke", filename="service", debug=settings.debug)
        cls.service_sticker = self.get_logger("service.sticker", filename="service", debug=settings.debug)
        cls.service_notification = self.get_logger("service.notification", filename="service", debug=settings.debug)
        cls.service_meal = self.get_logger("service.meal", filename="service", debug=settings.debug)
        cls.service_event = self.get_logger("service.event", filename="service", debug=settings.debug)
        cls.service_auction = self.get_logger("service.auction", filename="service", debug=settings.debug)

        cls.initialized = True

    @staticmethod
    def _initialize_log_file(path: str):
        """로그 파일이 없으면 생성하고 초기화 메시지를 작성합니다."""
        if not os.path.exists(path):
            try:
                with open(path, "w", encoding="utf-8") as f:
                    f.write(
                        f"====== Log Initialized at {datetime.now(TIMEZONE).strftime('%Y-%m-%d %H:%M:%S')} ======\n"
                    )
            except PermissionError:
                # 다른 프로세스가 이미 파일을 생성/사용 중인 경우 무시
                pass

    @classmethod
    def _get_file_handler(cls, filename: str, *, level: int = logging.NOTSET) -> logging.Handler:
        """
        파일 핸들러를 생성하거나 캐시된 핸들러를 반환합니다.

        Args:
            filename: 로그 파일 이름 (확장자 제외). `LOG_RETENTION_DAYS`에 등록된 이름이어야 합니다.
            level: 핸들러 레벨. 기본값(NOTSET)이면 로거 레벨을 통과한 로그를 모두 기록합니다.
        """
        log_path = os.path.join(cls.LOG_DIR, f"{filename}.log")

        if log_path in cls._file_handlers:
            return cls._file_handlers[log_path]

        cls._initialize_log_file(log_path)

        # delay=True를 사용하여 파일이 실제로 기록될 때까지 열지 않음 (Windows 파일 잠금 문제 완화)
        file_handler = KSTTimedRotatingFileHandler(
            log_path,
            backup_count=LOG_RETENTION_DAYS[filename],
            encoding="utf-8",
            delay=True,
        )
        file_handler.setFormatter(KSTFormatter(LOG_FORMAT, datefmt=LOG_DATE_FORMAT))
        file_handler.setLevel(level)

        cls._file_handlers[log_path] = file_handler
        return file_handler

    @classmethod
    def get_logger(
        cls,
        name: str = "root",
        *,
        filename: str | None = None,
        debug: bool = False,
        add_stream: bool = True,
        debug_level: int = logging.DEBUG,
        default_level: int = logging.INFO,
    ) -> logging.Logger:
        """
        로거를 생성하거나 가져옵니다.

        Args:
            name: 로거 이름
            filename: 로그 파일 이름 (확장자 제외, `LOG_RETENTION_DAYS`에 등록된 이름). None이면 `server`
            debug: 디버그 모드 여부 (True면 파일과 콘솔에 DEBUG 레벨까지 기록)
            add_stream: 콘솔 출력 여부

            debug_level: 디버그 모드 활성화시 로그 레벨
            default_level: 디버그 모드 비활성화시 로그 레벨
        """
        if name in cls._loggers:
            return cls._loggers[name]

        if filename is None:
            filename = "server"

        logger = logging.getLogger(name)

        # 이미 핸들러가 설정된 경우, 기존 핸들러 제거 (재설정을 위해)
        if logger.handlers:
            for handler in logger.handlers[:]:
                logger.removeHandler(handler)

        # 레벨은 로거에서 한 번만 거릅니다. 파일과 콘솔이 같은 레벨로 기록되고,
        # 꺼진 레벨(예: 운영의 DEBUG)은 메시지를 만들기 전에 버려집니다.
        logger.setLevel(debug_level if debug else default_level)

        # 파일 핸들러 (로거 레벨을 통과한 로그 모두)
        logger.addHandler(cls._get_file_handler(filename))

        # 오류 로그 파일 핸들러 (WARNING 이상만 모아서 한 번 더 기록)
        logger.addHandler(cls._get_file_handler(ERROR_LOG_FILE, level=logging.WARNING))

        # 스트림 핸들러 (콘솔용)
        if add_stream:
            stream_handler = logging.StreamHandler(stdout)
            stream_handler.setFormatter(CustomFormatter())
            logger.addHandler(stream_handler)

        # 전파 방지 (상위 로거로 로그가 중복 전송되는 것 방지)
        logger.propagate = False

        cls._loggers[name] = logger
        return logger
