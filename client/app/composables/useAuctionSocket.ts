import type { AuctionRanking, AuctionResponse } from "@miraepass/api-client";

// 백엔드 AuctionSubData와 동일한 형태. WS 전용 메시지라 OpenAPI 스펙에는 포함되지 않지만,
// data는 REST 응답과 같은 모델(AuctionResponse, AuctionRanking)이므로 SDK 타입을 그대로 쓴다.
type AuctionSubData = { type: "auction"; data: AuctionResponse } | { type: "ranking"; data: AuctionRanking };

// 포인트 경매 실시간 정보 구독. `/auction/{id}/ws`는 OpenAPI 스펙에 포함되지 않아 SDK가 생성되지 않으므로 직접 연결한다.
// (useKaraokeSocket과 같은 재연결 구조)
export const useAuctionSocket = (
    auctionId: MaybeRefOrGetter<number>,
    enabled: MaybeRefOrGetter<boolean> = true,
) => {
    const auction = ref<AuctionResponse | null>(null);
    const ranking = ref<AuctionRanking | null>(null);
    const isConnected = ref<boolean>(false);

    // 재연결에 성공할 때마다 갱신되는 타임스탬프. 연결 직후 서버가 전체 상태를 다시 보내 주므로
    // 호출 측은 보통 따로 할 일이 없지만, 필요하면 REST로 다시 맞추는 신호로 쓸 수 있다.
    const reconnectedAt = ref<number>(0);

    let ws: WebSocket | null = null;
    let reconnectTimeout: ReturnType<typeof setTimeout> | undefined;
    let reconnectDelay = 1000;
    let stopped = false;
    let hasConnectedOnce = false;

    const cleanupSocket = () => {
        clearTimeout(reconnectTimeout);
        if (ws) {
            ws.onopen = null;
            ws.onmessage = null;
            ws.onclose = null;
            ws.onerror = null;
            ws.close();
            ws = null;
        }
        isConnected.value = false;
    };

    const connect = () => {
        if (!import.meta.client || stopped) return;
        cleanupSocket();

        const id = toValue(auctionId);
        const protocol = location.protocol === "https:" ? "wss" : "ws";
        const socket = new WebSocket(`${protocol}://${location.host}/api/auction/${id}/ws`);
        ws = socket;

        socket.onopen = () => {
            isConnected.value = true;
            reconnectDelay = 1000;
            if (hasConnectedOnce) reconnectedAt.value = Date.now();
            hasConnectedOnce = true;
        };
        socket.onmessage = (event) => {
            const payload = JSON.parse(event.data) as AuctionSubData;
            switch (payload.type) {
                case "auction":
                    auction.value = payload.data;
                    break;
                case "ranking":
                    ranking.value = payload.data;
                    break;
            }
        };
        socket.onclose = () => {
            isConnected.value = false;
            if (stopped || !toValue(enabled)) return;
            reconnectTimeout = setTimeout(() => {
                reconnectDelay = Math.min(reconnectDelay * 2, 15000);
                connect();
            }, reconnectDelay);
        };
        socket.onerror = () => socket.close();
    };

    if (import.meta.client) {
        watchEffect(() => {
            if (toValue(enabled)) connect();
            else cleanupSocket();
        });
    }

    onScopeDispose(() => {
        stopped = true;
        cleanupSocket();
    });

    return { auction, ranking, isConnected, reconnectedAt };
};
