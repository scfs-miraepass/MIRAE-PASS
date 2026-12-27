import type { AuctionStatus, UserSummary } from "@miraepass/api-client";

export function auctionStatusLabel(status?: AuctionStatus | string | null): string {
    switch (status) {
        case "In_Progress":
            return "진행 중";
        case "Closed":
            return "종료";
        case "Cancelled":
            return "취소됨";
        case "Pending":
        default:
            return "대기 중";
    }
}

export function auctionStatusColor(status?: AuctionStatus | string | null): "neutral" | "warning" | "success" | "error" {
    switch (status) {
        case "In_Progress":
            return "warning";
        case "Closed":
            return "success";
        case "Cancelled":
            return "error";
        case "Pending":
        default:
            return "neutral";
    }
}

// 이름 뒤에 학년·반을 붙인 표시용 라벨
export function auctionUserLabel(user: UserSummary | null | undefined, fallback = "-"): string {
    if (!user) return fallback;
    return user.grade != null && user.number != null ? `${user.name} (${user.grade}-${user.number})` : user.name;
}

// 서버가 보낸 에러 메시지를 꺼낸다. 없으면 fallback 문구
export function auctionErrorMessage(err: unknown, fallback = "지속적으로 발생하는 경우 관리자에게 문의 바랍니다."): string {
    return err && typeof err === "object" && "message" in err ? String((err as { message: unknown }).message) : fallback;
}

// 중계(전광판) 화면 주소. admin은 운영에서 client와 같은 출처(/admin/) 아래에 있으므로 현재 출처를 그대로 쓴다.
// (개발 환경에서는 admin이 5234 포트에서 따로 떠 있어 client 주소(3000)로 바꿔 열어야 한다)
export function auctionLiveUrl(auctionId: number): string {
    return `${location.origin}/auction/${auctionId}/live`;
}
