import type { AuctionResponse, AuctionStatus, UserSummary } from "@miraepass/api-client";

export const AUCTION_STATUS_LABEL: Record<string, string> = {
    Pending: "대기 중",
    In_Progress: "진행 중",
    Closed: "종료",
    Cancelled: "취소됨",
};

export const auctionStatusLabel = (status?: string | null) =>
    (status && AUCTION_STATUS_LABEL[status]) ?? "알 수 없음";

// Nuxt UI 의미 색. 진행 중은 primary, 대기는 warning, 종료는 neutral, 취소는 error
export const auctionStatusColor = (status?: AuctionStatus | string | null) => {
    switch (status) {
        case "In_Progress":
            return "primary" as const;
        case "Pending":
            return "warning" as const;
        case "Cancelled":
            return "error" as const;
        default:
            return "neutral" as const;
    }
};

// 종료·취소되어 더 이상 바뀌지 않는 상태인지
export const isAuctionFinished = (status?: AuctionStatus | string | null) =>
    status === "Closed" || status === "Cancelled";

// 백엔드 Auction.next_min_bid와 같은 규칙: 첫 입찰은 시작 가격 이상,
// 이후 입찰은 max(시작 가격, 현재 최고가 + 최소 변동 가격) 이상이어야 한다.
export const auctionNextMinBid = (
    auction: Pick<AuctionResponse, "start_price" | "min_increment">,
    highest: number | null | undefined,
) => (highest == null ? auction.start_price : Math.max(auction.start_price, highest + auction.min_increment));

// 백엔드 Auction.next_max_bid와 같은 규칙: 최대 변동 가격이 없으면 null(제한 없음),
// 있으면 (입찰이 없으면 시작 가격, 있으면 현재 최고가) + 최대 변동 가격까지만 걸 수 있다.
// 시작 가격을 크게 올려 최소 입찰 금액이 이 값을 넘으면 최소 입찰 금액을 그대로 상한으로 둔다.
export const auctionNextMaxBid = (
    auction: Pick<AuctionResponse, "start_price" | "min_increment" | "max_increment">,
    highest: number | null | undefined,
) => {
    if (auction.max_increment == null) return null;
    const base = highest == null ? auction.start_price : highest;
    return Math.max(auctionNextMinBid(auction, highest), base + auction.max_increment);
};

// 이름 뒤에 학년·반을 붙인 표시용 라벨
export const auctionUserLabel = (user: UserSummary | null | undefined, fallback = "알 수 없음") => {
    if (!user) return fallback;
    return user.grade != null && user.number != null ? `${user.name} (${user.grade}학년 ${user.number}반)` : user.name;
};

// API 응답 에러 객체에서 사람이 읽을 수 있는 메시지를 뽑아낸다. (utils/karaoke.ts의 karaokeErrorMessage와 동일)
export const auctionErrorMessage = (err: unknown, fallback = "요청을 처리하지 못했어요.") =>
    err && typeof err === "object" && "message" in err ? String((err as { message: unknown }).message) : fallback;

// 데스크탑 중계 화면 경로. app.vue의 모바일 전용·PWA 설치 게이트와 로그인 후 이동에서 예외로 다룬다.
export const AUCTION_LIVE_PATH = /^\/auction\/\d+\/live$/;
export const isAuctionLivePath = (value: unknown): value is string =>
    typeof value === "string" && AUCTION_LIVE_PATH.test(value);

// 로그인이 필요해 `/login`으로 보낼 때, 중계 화면이면 로그인 후 돌아올 수 있도록 `redirect`를 붙인다.
export const loginPathFor = (path: string) =>
    isAuctionLivePath(path) ? `/login?redirect=${encodeURIComponent(path)}` : "/login";

// 로그인 후 이동할 곳. 중계 화면 경로만 허용하고 그 밖의 값은 홈으로 보낸다. (열린 리다이렉트 방지)
export const loginRedirectTarget = (redirect: unknown) => (isAuctionLivePath(redirect) ? redirect : "/");
