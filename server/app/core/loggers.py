import logging
import os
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
    service_quest: logging.Logger = ...
    service_karaoke: logging.Logger = ...
    service_sticker: logging.Logger = ...
    service_meal: logging.Logger = ...
    service_event: logging.Logger = ...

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

        for logger_name in ["uvicorn", "uvicorn.access", "uvicorn.error", "fastapi"]:
            self.get_logger(logger_name, filename="server", debug=settings.debug)

        self.get_logger(
            "sqlalchemy.engine",
            filename="database",
            debug=settings.database_debug,
            default_level=logging.WARNING,
        )
        self.get_logger("sqlalchemy.pool", filename="database", debug=settings.database_debug)

        cls.global_ = self.get_logger("global", debug=settings.debug)
        cls.redis = self.get_logger("redis", debug=settings.debug)
        cls.database = self.get_logger("database", filename="database", debug=settings.debug)

        cls.service = self.get_logger("service", filename="service", debug=settings.debug)
        cls.service_point = self.get_logger("service.point", filename="service", debug=settings.debug)
        cls.service_post = self.get_logger("service.post", filename="service", debug=settings.debug)
        cls.service_quest = self.get_logger("service.quest", filename="service", debug=settings.debug)
        cls.service_karaoke = self.get_logger("service.karaoke", filename="service", debug=settings.debug)
        cls.service_sticker = self.get_logger("service.sticker", filename="service", debug=settings.debug)
        cls.service_meal = self.get_logger("service.meal", filename="service", debug=settings.debug)
        cls.service_event = self.get_logger("service.event", filename="service", debug=settings.debug)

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
    def _get_file_handler(cls, filename: str) -> logging.Handler:
        """파일 핸들러를 생성하거나 캐시된 핸들러를 반환합니다."""
        log_path = os.path.join(cls.LOG_DIR, f"{filename}.log")

        if log_path in cls._file_handlers:
            return cls._file_handlers[log_path]

        cls._initialize_log_file(log_path)

        file_formatter = KSTFormatter(
            "%(asctime)s | %(levelname)-8s | %(name)-40s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

        # delay=True를 사용하여 파일이 실제로 기록될 때까지 열지 않음 (Windows 파일 잠금 문제 완화)
        file_handler = KSTTimedRotatingFileHandler(
            log_path,
            backup_count=30,
            encoding="utf-8",
            delay=True,
        )
        file_handler.setFormatter(file_formatter)
        file_handler.setLevel(logging.DEBUG)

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
            filename: 로그 파일 이름 (확장자 제외). None이면 name 사용
            debug: 디버그 모드 여부 (True면 콘솔에도 DEBUG 레벨 출력)
            add_stream: 콘솔 출력 여부

            debug_level: 디버그 모드 활성화시 로그 레벨
            default_level: 디버그 모드 비활성화시 로그 레벨
        """
        if name in cls._loggers:
            return cls._loggers[name]

        if filename is None:
            filename = name

        logger = logging.getLogger(name)

        # 이미 핸들러가 설정된 경우, 기존 핸들러 제거 (재설정을 위해)
        if logger.handlers:
            for handler in logger.handlers[:]:
                logger.removeHandler(handler)

        logger.setLevel(logging.DEBUG)  # 기본 레벨은 DEBUG로 설정하고 핸들러에서 필터링

        # 파일 핸들러 (DEBUG 레벨 이상 모두 기록)
        logger.addHandler(cls._get_file_handler(filename))

        # 전체 로그 파일 핸들러
        logger.addHandler(cls._get_file_handler("global"))

        # 스트림 핸들러 (콘솔용)
        if add_stream:
            stream_handler = logging.StreamHandler(stdout)
            stream_handler.setFormatter(CustomFormatter())
            stream_handler.setLevel(debug_level if debug else default_level)
            logger.addHandler(stream_handler)

        # 전파 방지 (상위 로거로 로그가 중복 전송되는 것 방지)
        logger.propagate = False

        cls._loggers[name] = logger
        return logger
