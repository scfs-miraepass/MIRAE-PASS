from zoneinfo import ZoneInfo

TIMEZONE = ZoneInfo("Asia/Seoul")
"""
서비스 전체(DB 저장 · 비교, 응답, 로그, 스케줄러)에서 쓰는 시간대.
DB 서버나 실행 환경의 시간대와 관계없이 항상 학교 기준(KST)으로 맞춥니다.
"""

DB_TIME_ZONE = "+09:00"
"""
DB 접속 세션에 지정할 시간대(`SET time_zone`). `TIMEZONE`과 같은 시각이어야 합니다.
MySQL에 시간대 이름 표가 없어도 동작하도록 이름(`Asia/Seoul`) 대신 오프셋으로 지정합니다. (KST는 서머타임이 없음)
"""
