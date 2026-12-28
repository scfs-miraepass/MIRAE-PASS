<script setup lang="ts">
import type { AuctionRanking, AuctionResponse } from "@miraepass/api-client";
import { auctionNextMaxBid, auctionNextMinBid, auctionStatusLabel, isAuctionFinished } from "@/utils/auction";

// 데스크탑 · 프로젝터용 중계(전광판) 화면. app.vue의 모바일 전용 · PWA 설치 게이트는 `allowDesktop` 메타로 건너뛴다.
// 프로젝터에 바로 띄울 수 있도록 로그인 없이 연다. (auth.global.ts가 이 경로를 건너뛰고, 쓰는 API도 로그인 없이 열려 있음)
definePageMeta({
    layout: "live",
    allowDesktop: true,
});

const LIVE_RANK_LIMIT = 10;
// 확대 배율의 기준 크기. 시안(정사각형)을 1000px 폭 기준으로 그린 뒤 화면 크기에 비례해 CSS zoom으로 키운다.
const BASE_WIDTH = 1100;
const BASE_HEIGHT = 1000;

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
const nextMaxBid = computed(() => (auction.value ? auctionNextMaxBid(auction.value, highest.value) : null));
const finished = computed(() => isAuctionFinished(auction.value?.status));

// 강조할 행: 종료 후에는 실제 낙찰자(포인트 부족으로 1위가 아닐 수 있음), 진행 중에는 1위
const highlightId = computed(() => (finished.value ? (auction.value?.winner_id ?? null) : (leader.value?.bidder_id ?? null)));

// 최고가가 바뀔 때 숫자를 잠깐 강조한다.
const flash = ref<boolean>(false);
let flashTimeout: ReturnType<typeof setTimeout> | undefined;
watch(highest, (value, old) => {
    if (old == null || value === old) return;
    flash.value = true;
    clearTimeout(flashTimeout);
    flashTimeout = setTimeout(() => (flash.value = false), 700);
});

// 화면 크기에 따른 확대 배율
const scale = ref<number>(1);
const updateScale = () => {
    scale.value = Math.min(Math.max(Math.min(innerWidth / BASE_WIDTH, innerHeight / BASE_HEIGHT), 0.8), 2.5);
};
if (import.meta.client) {
    onMounted(() => {
        updateScale();
        addEventListener("resize", updateScale);
    });
}
onUnmounted(() => {
    clearTimeout(flashTimeout);
    if (import.meta.client) removeEventListener("resize", updateScale);
});

const rankIcon = (rank: number) => (rank === 1 ? "🥇" : rank === 2 ? "🥈" : rank === 3 ? "🥉" : null);
const classLabel = (item: (typeof rankingItems.value)[number]) =>
    item.bidder?.grade != null && item.bidder?.number != null ? `${item.bidder.grade}학년 ${item.bidder.number}반` : "";
</script>

<template>
    <div class="flex-1 flex flex-col items-center justify-center text-2xl text-slate-500" v-if="notFound">
        경매를 찾을 수 없어요.
    </div>
    <div class="flex-1 flex flex-col items-center justify-center text-2xl text-slate-500" v-else-if="!auction">
        불러오는 중..
    </div>

    <div class="flex-1 flex justify-center items-start" v-else>
        <div class="w-[1000px] px-6 py-12 flex flex-col" :style="{ zoom: scale }">
            <!-- 상단: 제목 + 연결 상태 -->
            <header class="flex items-center justify-between pb-6 border-b border-slate-800">
                <h1 class="flex items-center gap-3 text-[34px] font-bold">
                    <UIcon name="i-ph-gavel" class="text-slate-400" />
                    실시간 경매
                </h1>
                <p class="flex items-center gap-2 text-[17px]" :class="isConnected ? 'text-emerald-400' : 'text-rose-400'">
                    <span class="size-2.5 rounded-full" :class="isConnected ? 'bg-emerald-400' : 'bg-rose-400 animate-pulse'" />
                    {{ isConnected ? "실시간" : "다시 연결 중" }}
                </p>
            </header>

            <!-- 히어로: 물품(좌) | 현재가 · 결과(우) -->
            <section class="mt-8 rounded-3xl bg-[#111a2e] border border-slate-800 px-8 py-9 flex items-center gap-8">
                <div class="flex-1 min-w-0">
                    <UBadge color="primary" variant="solid" size="lg" class="rounded-full px-3.5 text-[15px] font-semibold">
                        {{ auctionStatusLabel(auction.status) }}
                    </UBadge>
                    <h2 class="mt-5 text-[40px] leading-tight font-bold break-keep">
                        {{ auction.name }} <span class="tossface">🎁</span>
                    </h2>
                    <p class="mt-3 text-[19px] text-slate-400 break-keep" v-if="auction.description">{{ auction.description }}</p>
                </div>
                <div class="self-stretch w-px bg-slate-800 shrink-0" />
                <div class="shrink-0 text-right min-w-[240px]">
                    <template v-if="auction.status === 'Cancelled'">
                        <p class="text-[17px] text-slate-400">경매 취소</p>
                        <p class="mt-3 text-[26px] font-bold text-slate-300 leading-tight">포인트 차감 없이<br />끝났어요</p>
                    </template>
                    <template v-else-if="finished">
                        <p class="text-[17px] text-slate-400">낙찰</p>
                        <template v-if="auction.winner">
                            <p class="mt-1 text-[56px] font-bold text-blue-400 leading-none">
                                {{ (auction.winning_amount ?? 0).toLocaleString() }}<span class="text-[30px]">P</span>
                            </p>
                            <p class="mt-4 text-[19px] text-slate-300"><span class="tossface">🏆</span> {{ auction.winner.name }}</p>
                        </template>
                        <p class="mt-3 text-[26px] font-bold text-slate-300" v-else>유찰 (낙찰자 없음)</p>
                    </template>
                    <template v-else-if="auction.status === 'Pending'">
                        <p class="text-[17px] text-slate-400">시작 가격</p>
                        <p class="mt-1 text-[56px] font-bold text-blue-400 leading-none">
                            {{ auction.start_price.toLocaleString() }}<span class="text-[30px]">P</span>
                        </p>
                        <p class="mt-4 text-[17px] text-slate-400">곧 시작합니다</p>
                    </template>
                    <template v-else>
                        <p class="text-[17px] text-slate-400">현재 최고가</p>
                        <p
                            class="mt-1 text-[56px] font-bold leading-none transition-all duration-300 origin-right"
                            :class="flash ? 'text-amber-300 scale-105' : 'text-blue-400'"
                        >
                            <template v-if="highest != null">{{ highest.toLocaleString() }}<span class="text-[30px]">P</span></template>
                            <span class="text-slate-500" v-else>입찰 없음</span>
                        </p>
                        <p class="mt-4 text-[17px] text-slate-400 leading-relaxed">
                            다음 입찰 {{ nextMinBid.toLocaleString() }}P 이상<template v-if="nextMaxBid != null">
                                ~ {{ nextMaxBid.toLocaleString() }}P</template
                            ><br />
                            최소 변동 {{ auction.min_increment.toLocaleString() }}P<template v-if="auction.max_increment != null">
                                · 최대 변동 {{ auction.max_increment.toLocaleString() }}P</template
                            >
                        </p>
                    </template>
                </div>
            </section>

            <!-- 순위 -->
            <section class="mt-9">
                <div class="flex items-center justify-between">
                    <h3 class="text-[30px] font-bold">실시간 순위</h3>
                    <p class="flex items-center gap-2 text-[19px] text-slate-400">
                        <UIcon name="i-ph-users" />
                        {{ rankingItems.length }}명 참여
                    </p>
                </div>
                <div class="mt-5 px-7 grid grid-cols-[72px_1fr_auto] text-[18px] text-slate-400">
                    <span>순위</span>
                    <span>참가자</span>
                    <span>입찰가</span>
                </div>
                <p class="mt-3 rounded-2xl bg-[#111a2e] border border-slate-800 py-10 text-center text-[20px] text-slate-500" v-if="visibleRanking.length <= 0">
                    아직 입찰이 없어요
                </p>
                <TransitionGroup v-else tag="ol" name="rank" class="relative mt-3 flex flex-col gap-3">
                    <li
                        v-for="item in visibleRanking"
                        :key="item.bidder_id"
                        class="grid grid-cols-[72px_1fr_auto] items-center rounded-2xl px-7 py-5 border"
                        :class="item.bidder_id === highlightId ? 'bg-[#0f1f3d] border-blue-500' : 'bg-[#111a2e] border-slate-800'"
                    >
                        <p class="text-center" :class="rankIcon(item.rank) ? 'text-[32px] tossface leading-none' : 'text-[22px] text-slate-400 font-semibold'">
                            {{ rankIcon(item.rank) ?? item.rank }}
                        </p>
                        <div class="min-w-0">
                            <p class="flex items-center gap-2.5 text-[24px] font-semibold truncate">
                                {{ item.bidder?.name ?? "알 수 없음" }}
                                <span
                                    v-if="item.bidder_id === highlightId"
                                    class="rounded-full bg-amber-400/15 text-amber-300 text-[13px] font-semibold px-2.5 py-0.5"
                                >
                                    {{ finished ? "낙찰" : "최고 입찰" }}
                                </span>
                            </p>
                            <p class="text-[17px] text-slate-400" v-if="classLabel(item)">{{ classLabel(item) }}</p>
                        </div>
                        <p class="text-[34px] font-bold" :class="item.bidder_id === highlightId ? 'text-blue-400' : 'text-white'">
                            {{ item.amount.toLocaleString() }}P
                        </p>
                    </li>
                </TransitionGroup>
            </section>

            <p class="mt-8 flex items-center gap-2 text-[18px] text-slate-500">
                <span class="size-2.5 rounded-full bg-emerald-400" />
                입찰 현황이 실시간으로 업데이트됩니다.
            </p>
        </div>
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
