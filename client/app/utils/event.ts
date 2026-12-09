// 참여 기록 시각을 "12월 4일 14:05" 형태로 보여준다.
export const eventTimeLabel = (value: string | Date) =>
    new Date(value).toLocaleString("ko-KR", { month: "long", day: "numeric", hour: "2-digit", minute: "2-digit" });

// 이벤트 생성일을 "2026. 12. 4." 형태로 보여준다.
export const eventDateLabel = (value: string | Date) => new Date(value).toLocaleDateString("ko-KR");
