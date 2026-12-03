// API 응답 에러 객체에서 서버가 보낸 메시지를 꺼낸다. 요청 검증 실패(HttpValidationError)는 message 필드가 없으므로 fallback 문구를 사용한다.
export const eventErrorMessage = (err: unknown, fallback = "요청을 처리하지 못했어요.") =>
    err && typeof err === "object" && "message" in err ? String((err as { message: unknown }).message) : fallback;

// 참여 기록 시각을 "12월 4일 14:05" 형태로 보여준다.
export const eventTimeLabel = (value: string | Date) =>
    new Date(value).toLocaleString("ko-KR", { month: "long", day: "numeric", hour: "2-digit", minute: "2-digit" });

// 이벤트 생성일을 "2026. 12. 4." 형태로 보여준다.
export const eventDateLabel = (value: string | Date) => new Date(value).toLocaleDateString("ko-KR");
