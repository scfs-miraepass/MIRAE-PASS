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

const rankIcon = (rank: number) => (rank === 1 ? "🥇" : rank === 2 ? "🥈" : rank === 3 ? "🥉" : null);
</script>

<template>
    <div class="flex-1 flex flex-col items-center justify-center text-h5 text-white/50" v-if="notFound">
        경매를 찾을 수 없어요.
    </div>
    <div class="flex-1 flex flex-col items-center justify-center text-h5 text-white/50" v-else-if="!auction">
        불러오는 중..
    </div>

    <div class="flex-1 flex flex-col p-[4vw] gap-[3vh]" v-else>
        <!-- 상단: 상태 + 물품 -->
        <header class="flex items-start justify-between gap-6">
            <div class="min-w-0">
                <UBadge :color="auctionStatusColor(auction.status)" variant="subtle" size="xl" class="rounded-full mb-3 text-[1.2vw]">
                    {{ auctionStatusLabel(auction.status) }}
                </UBadge>
                <h1 class="text-[4.2vw] leading-tight font-bold break-keep">{{ auction.name }}</h1>
                <p class="text-[1.6vw] text-white/60 mt-2 whitespace-pre-line break-keep" v-if="auction.description">
                    {{ auction.description }}
                </p>
            </div>
            <div class="flex items-center gap-2 shrink-0 text-[1.1vw] text-white/50">
                <span class="size-[0.8vw] rounded-full" :class="isConnected ? 'bg-success' : 'bg-error animate-pulse'" />
                {{ isConnected ? "실시간 연결됨" : "다시 연결 중" }}
            </div>
        </header>

        <!-- 본문: 현재가(좌) + 순위(우) -->
        <main class="flex-1 grid grid-cols-5 gap-[3vw] min-h-0">
            <section class="col-span-2 flex flex-col justify-center">
                <template v-if="auction.status === 'Cancelled'">
                    <p class="text-[1.8vw] text-white/60">경매가 취소되었어요</p>
                    <p class="text-[2.2vw] text-white/40 mt-2">포인트는 차감되지 않아요</p>
                </template>
                <template v-else-if="finished">
                    <p class="text-[1.8vw] text-white/60">낙찰</p>
                    <template v-if="auction.winner">
                        <p class="text-[4.5vw] font-bold leading-tight mt-2 break-keep">
                            <span class="tossface">🏆</span> {{ auctionUserLabel(auction.winner) }}
                        </p>
                        <p class="text-[6.5vw] font-bold text-warning leading-none mt-4">
                            {{ (auction.winning_amount ?? 0).toLocaleString() }}<span class="text-[3vw] ml-1">P</span>
                        </p>
                    </template>
                    <p class="text-[3.5vw] font-bold text-white/70 mt-2" v-else>유찰 (낙찰자 없음)</p>
                </template>
                <template v-else-if="auction.status === 'Pending'">
                    <p class="text-[1.8vw] text-white/60">시작 가격</p>
                    <p class="text-[7vw] font-bold leading-none mt-2">
                        {{ auction.start_price.toLocaleString() }}<span class="text-[3vw] ml-1">P</span>
                    </p>
                    <p class="text-[1.8vw] text-white/50 mt-6">곧 시작합니다</p>
                </template>
                <template v-else>
                    <p class="text-[1.8vw] text-white/60">현재 최고가</p>
                    <p
                        class="text-[7vw] font-bold leading-none mt-2 transition-all duration-300"
                        :class="flash ? 'text-warning scale-105 origin-left' : 'text-white'"
                    >
                        <template v-if="highest != null">
                            {{ highest.toLocaleString() }}<span class="text-[3vw] ml-1">P</span>
                        </template>
                        <span class="text-white/40" v-else>입찰 없음</span>
                    </p>
                    <p class="text-[2.2vw] mt-4 text-white/80 break-keep" v-if="leader">
                        <span class="tossface">👑</span> {{ auctionUserLabel(leader.bidder) }}
                    </p>
                    <div class="mt-[4vh] grid grid-cols-2 gap-4 text-white/60">
                        <div>
                            <p class="text-[1.2vw]">다음 입찰 최소</p>
                            <p class="text-[2.4vw] font-semibold text-white">{{ nextMinBid.toLocaleString() }}P</p>
                        </div>
                        <div>
                            <p class="text-[1.2vw]">최소 변동 가격</p>
                            <p class="text-[2.4vw] font-semibold text-white">{{ auction.min_increment.toLocaleString() }}P</p>
                        </div>
                    </div>
                </template>
            </section>

            <section class="col-span-3 rounded-[2vw] bg-white/5 p-[2vw] flex flex-col min-h-0">
                <div class="flex items-center justify-between mb-[1.5vh]">
                    <p class="text-[1.8vw] font-bold">실시간 순위</p>
                    <p class="text-[1.3vw] text-white/50">{{ rankingItems.length }}명 참여</p>
                </div>
                <p class="flex-1 flex items-center justify-center text-[1.8vw] text-white/40" v-if="visibleRanking.length <= 0">
                    아직 입찰이 없어요
                </p>
                <TransitionGroup v-else tag="ol" name="rank" class="relative flex flex-col gap-[1.2vh] overflow-hidden">
                    <li
                        v-for="item in visibleRanking"
                        :key="item.bidder_id"
                        class="flex items-center justify-between rounded-[1vw] px-[1.5vw] py-[1vh]"
                        :class="item.rank === 1 ? 'bg-warning/20' : 'bg-white/5'"
                    >
                        <div class="flex items-center gap-[1vw] min-w-0">
                            <p class="w-[3vw] text-center shrink-0" :class="rankIcon(item.rank) ? 'text-[2.2vw] tossface' : 'text-[1.6vw] text-white/50 font-semibold'">
                                {{ rankIcon(item.rank) ?? item.rank }}
                            </p>
                            <p class="text-[1.8vw] truncate">{{ auctionUserLabel(item.bidder) }}</p>
                        </div>
                        <p class="text-[2vw] font-bold shrink-0">{{ item.amount.toLocaleString() }}P</p>
                    </li>
                </TransitionGroup>
            </section>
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
