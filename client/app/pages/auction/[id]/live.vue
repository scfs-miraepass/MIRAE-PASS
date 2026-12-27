<script setup lang="ts">
import type { AuctionRanking, AuctionResponse } from "@miraepass/api-client";
import AuctionStatusPanel from "~/components/auction/detail/status.vue";
import AuctionResult from "~/components/auction/detail/result.vue";
import RankingList from "~/components/auction/detail/rankingList.vue";
import { isAuctionFinished } from "@/utils/auction";

// 데스크탑 · 프로젝터용 중계(전광판) 화면. 모바일 상세 화면과 같은 컴포넌트를 세로 한 열로 두고 화면 크기에 맞춰 확대한다.
// app.vue의 모바일 전용 · PWA 설치 게이트는 `allowDesktop` 메타로 건너뛴다.
definePageMeta({
    permissions: [UserPermission.VIEW_AUCTION] as PermissionCondition,
    layout: "live",
    allowDesktop: true,
});

const LIVE_RANK_LIMIT = 10;
// 확대 배율의 기준 크기. 이 폭·높이를 가득 채우는 화면에서 배율 1이 되고, 더 큰 화면에서는 비례해 커진다.
const BASE_WIDTH = 720;
const BASE_HEIGHT = 640;

// 전광판에 스크롤바가 생기지 않도록 이 페이지가 떠 있는 동안 문서 스크롤을 막는다.
useHead({ bodyAttrs: { class: "overflow-hidden" }, htmlAttrs: { class: "overflow-hidden" } });

const route = useRoute();
const auctionId = computed(() => Number(route.params.id));

const detail = ref<AuctionResponse | null>(null);
const initialRanking = ref<AuctionRanking | null>(null);
const notFound = ref<boolean>(false);

const fetchAll = async () => {
    const req = await $API.getAuction({ path: { auction_id: auctionId.value } });
    if (req.error) {
        notFound.value = true;
        return;
    }
    detail.value = req.data.data;
    const rankReq = await $API.getAuctionRanking({ path: { auction_id: auctionId.value } });
    if (!rankReq.error) initialRanking.value = rankReq.data.data;
};
await fetchAll();

// 중계 화면은 종료 결과를 띄운 채로 두는 용도이므로, 종료 뒤에도 연결을 끊지 않고 그대로 둔다. (관리자가 다른 물품을 열면 페이지를 바꿈)
const { auction: socketAuction, ranking: socketRanking, isConnected } = useAuctionSocket(auctionId, () => !notFound.value);

const auction = computed(() => socketAuction.value ?? detail.value);
const rankingItems = computed(() => (socketRanking.value ?? initialRanking.value)?.ranking ?? []);
const leader = computed(() => rankingItems.value[0] ?? null);

// 화면 크기에 따른 확대 배율. 모바일용 컴포넌트를 그대로 쓰므로 CSS zoom으로 통째로 키운다.
const scale = ref<number>(1);
const updateScale = () => {
    scale.value = Math.min(Math.max(Math.min(innerWidth / BASE_WIDTH, innerHeight / BASE_HEIGHT), 1), 2.5);
};
if (import.meta.client) {
    onMounted(() => {
        updateScale();
        addEventListener("resize", updateScale);
    });
    onUnmounted(() => removeEventListener("resize", updateScale));
}
</script>

<template>
    <div class="flex-1 flex flex-col items-center justify-center text-ui-p1 opacity-50" v-if="notFound">
        <UIcon name="i-ph-smiley-sad-thin" class="text-h2 mb-1.5" />
        경매를 찾지 못했어요.
    </div>
    <div class="flex-1 flex flex-col items-center justify-center text-ui-p1 opacity-50" v-else-if="!auction">
        <UIcon name="i-ph-spinner-gap" class="text-h2 mb-1.5 animate-spin" />
        불러오는 중..
    </div>

    <div class="flex-1 flex justify-center min-h-0" v-else>
        <div class="w-full max-w-[520px] flex flex-col gap-3" :style="{ zoom: scale }">
            <!-- 상단: 제목 + 연결 상태 (모바일 헤더와 같은 자리, 뒤로가기 없음) -->
            <div class="flex items-center justify-between mb-1">
                <p class="text-2xl font-bold text-gray-900 dark:text-white">포인트 경매</p>
                <p class="flex items-center gap-1.5 text-ui-p2 light:text-black/50 dark:text-white/50">
                    <span class="size-2 rounded-full" :class="isConnected ? 'bg-success' : 'bg-error animate-pulse'" />
                    {{ isConnected ? "실시간" : "다시 연결 중" }}
                </p>
            </div>

            <!-- 종료 · 취소: 결과 / 진행 중 · 대기: 상태 (모바일 상세와 같은 컴포넌트) -->
            <AuctionResult v-if="isAuctionFinished(auction.status)" :auction="auction" />
            <AuctionStatusPanel v-else :auction="auction" :leader="leader" />

            <RankingList :items="rankingItems" :limit="LIVE_RANK_LIMIT" />
        </div>
    </div>
</template>
