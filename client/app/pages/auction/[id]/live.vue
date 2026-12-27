<script setup lang="ts">
import type { AuctionRanking, AuctionResponse } from "@miraepass/api-client";
import { auctionNextMinBid, auctionStatusColor, auctionStatusLabel, auctionUserLabel, isAuctionFinished } from "@/utils/auction";

// 데스크탑 · 프로젝터용 중계(전광판) 화면. app.vue의 모바일 전용 · PWA 설치 게이트는 `allowDesktop` 메타로 건너뛴다.
definePageMeta({
    permissions: [UserPermission.VIEW_AUCTION] as PermissionCondition,
    layout: "live",
    allowDesktop: true,
});

const LIVE_RANK_LIMIT = 10;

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
const visibleRanking = computed(() => rankingItems.value.slice(0, LIVE_RANK_LIMIT));
const leader = computed(() => rankingItems.value[0] ?? null);
const highest = computed(() => leader.value?.amount ?? auction.value?.highest_bid ?? null);
const nextMinBid = computed(() => (auction.value ? auctionNextMinBid(auction.value, highest.value) : 0));
const finished = computed(() => isAuctionFinished(auction.value?.status));

// 최고가가 바뀔 때 숫자를 잠깐 강조한다.
const flash = ref<boolean>(false);
let flashTimeout: ReturnType<typeof setTimeout> | undefined;
watch(highest, (value, old) => {
    if (old == null || value === old) return;
    flash.value = true;
    clearTimeout(flashTimeout);
    flashTimeout = setTimeout(() => (flash.value = false), 700);
});
onUnmounted(() => clearTimeout(flashTimeout));

// 강조할 행: 종료 후에는 실제 낙찰자(포인트 부족으로 1위가 아닐 수 있음), 진행 중에는 1위
const highlightId = computed(() => (finished.value ? (auction.value?.winner_id ?? null) : (leader.value?.bidder_id ?? null)));

const rankIcon = (rank: number) => (rank === 1 ? "🥇" : rank === 2 ? "🥈" : rank === 3 ? "🥉" : null);
</script>

<template>
    <div class="flex-1 flex flex-col items-center justify-center text-h5 light:text-black/50 dark:text-white/50" v-if="notFound">
        경매를 찾을 수 없어요.
    </div>
    <div class="flex-1 flex flex-col items-center justify-center text-h5 light:text-black/50 dark:text-white/50" v-else-if="!auction">
        불러오는 중..
    </div>

    <div class="flex-1 flex flex-col px-[3vw] py-[3vh] gap-[2.5vh] min-h-0" v-else>
        <!-- 상단 한 줄: 물품(좌) + 현재가 · 결과(우) -->
        <header class="flex items-end justify-between gap-[3vw] shrink-0 rounded-2xl light:bg-default dark:bg-muted px-[2vw] py-[2.2vh]">
            <div class="min-w-0">
                <div class="flex items-center gap-[1vw] mb-[1vh]">
                    <UBadge :color="auctionStatusColor(auction.status)" variant="subtle" size="xl" class="rounded-full text-[1.1vw]">
                        {{ auctionStatusLabel(auction.status) }}
                    </UBadge>
                    <span class="flex items-center gap-[0.5vw] text-[1vw] light:text-black/50 dark:text-white/50">
                        <span class="size-[0.7vw] rounded-full" :class="isConnected ? 'bg-success' : 'bg-error animate-pulse'" />
                        {{ isConnected ? "실시간" : "다시 연결 중" }}
                    </span>
                </div>
                <h1 class="text-[3.4vw] leading-tight font-bold break-keep truncate">{{ auction.name }}</h1>
                <p class="text-[1.3vw] light:text-black/50 dark:text-white/50 mt-[0.6vh] truncate" v-if="auction.description">{{ auction.description }}</p>
            </div>

            <div class="shrink-0 text-right">
                <template v-if="auction.status === 'Cancelled'">
                    <p class="text-[1.3vw] light:text-black/50 dark:text-white/50">경매 취소</p>
                    <p class="text-[2.6vw] font-bold text-error leading-tight">포인트 차감 없이 끝났어요</p>
                </template>
                <template v-else-if="finished">
                    <p class="text-[1.3vw] light:text-black/50 dark:text-white/50">낙찰</p>
                    <template v-if="auction.winner">
                        <p class="text-[4.6vw] font-bold text-primary leading-none">
                            {{ (auction.winning_amount ?? 0).toLocaleString() }}<span class="text-[2vw] ml-1">P</span>
                        </p>
                        <p class="text-[1.8vw] mt-[0.8vh] break-keep"><span class="tossface">🏆</span> {{ auctionUserLabel(auction.winner) }}</p>
                    </template>
                    <p class="text-[2.6vw] font-bold light:text-black/50 dark:text-white/50 leading-tight" v-else>유찰 (낙찰자 없음)</p>
                </template>
                <template v-else-if="auction.status === 'Pending'">
                    <p class="text-[1.3vw] light:text-black/50 dark:text-white/50">시작 가격 · 곧 시작합니다</p>
                    <p class="text-[4.6vw] font-bold leading-none">
                        {{ auction.start_price.toLocaleString() }}<span class="text-[2vw] ml-1">P</span>
                    </p>
                </template>
                <template v-else>
                    <p class="text-[1.3vw] light:text-black/50 dark:text-white/50">현재 최고가</p>
                    <p
                        class="text-[4.6vw] font-bold leading-none transition-all duration-300 origin-right"
                        :class="flash ? 'text-primary scale-105' : ''"
                    >
                        <template v-if="highest != null">
                            {{ highest.toLocaleString() }}<span class="text-[2vw] ml-1">P</span>
                        </template>
                        <span class="light:text-black/40 dark:text-white/40" v-else>입찰 없음</span>
                    </p>
                    <p class="text-[1.2vw] light:text-black/50 dark:text-white/50 mt-[0.8vh]">
                        다음 입찰 <span class="light:text-black dark:text-white font-semibold">{{ nextMinBid.toLocaleString() }}P</span> 이상
                        · 최소 변동 <span class="light:text-black dark:text-white font-semibold">{{ auction.min_increment.toLocaleString() }}P</span>
                    </p>
                </template>
            </div>
        </header>

        <!-- 순위: 남은 높이를 전부 차지하고, 행 높이는 화면에 맞춰 늘어난다 -->
        <main class="flex-1 flex flex-col min-h-0 rounded-2xl light:bg-default dark:bg-muted px-[2vw] py-[2vh]">
            <div class="flex items-center justify-between mb-[1vh] shrink-0">
                <p class="text-[1.5vw] font-bold">실시간 순위</p>
                <p class="text-[1.2vw] light:text-black/50 dark:text-white/50">{{ rankingItems.length }}명 참여</p>
            </div>
            <p class="flex-1 flex items-center justify-center text-[2vw] light:text-black/40 dark:text-white/40" v-if="visibleRanking.length <= 0">
                아직 입찰이 없어요
            </p>
            <TransitionGroup v-else tag="ol" name="rank" class="relative flex-1 flex flex-col gap-[1vh] min-h-0">
                <li
                    v-for="item in visibleRanking"
                    :key="item.bidder_id"
                    class="flex-1 min-h-0 flex items-center justify-between rounded-[1vw] px-[1.5vw]"
                    :class="item.bidder_id === highlightId ? 'light:bg-primary/10 dark:bg-primary/20' : 'light:bg-elevated dark:bg-default'"
                >
                    <div class="flex items-center gap-[1.2vw] min-w-0">
                        <p class="w-[3vw] text-center shrink-0 leading-none" :class="rankIcon(item.rank) ? 'text-[2.4vw] tossface' : 'text-[1.8vw] light:text-black/50 dark:text-white/50 font-semibold'">
                            {{ rankIcon(item.rank) ?? item.rank }}
                        </p>
                        <p class="text-[2vw] truncate leading-none" :class="{ 'font-bold': item.bidder_id === highlightId }">{{ auctionUserLabel(item.bidder) }}</p>
                    </div>
                    <p class="text-[2.2vw] font-bold shrink-0 leading-none" :class="{ 'text-primary': item.bidder_id === highlightId }">{{ item.amount.toLocaleString() }}P</p>
                </li>
            </TransitionGroup>
        </main>
    </div>
</template>

<style scoped>
.rank-enter-active,
.rank-move {
    transition: all 0.4s ease;
}
.rank-leave-active {
    transition: all 0.2s ease;
    position: absolute;
    width: 100%;
}
.rank-enter-from {
    opacity: 0;
    transform: translateY(-16px);
}
.rank-leave-to {
    opacity: 0;
}
</style>
