<script setup lang="ts">
import type { AuctionRanking, AuctionResponse } from "@miraepass/api-client";
import KaraokeHeader from "~/components/karaoke/header.vue";
import AuctionStatusPanel from "~/components/auction/detail/status.vue";
import AuctionResult from "~/components/auction/detail/result.vue";
import RankingList from "~/components/auction/detail/rankingList.vue";
import BidForm from "~/components/auction/detail/bidForm.vue";
import { auctionErrorMessage, auctionNextMaxBid, auctionNextMinBid, isAuctionFinished } from "@/utils/auction";

definePageMeta({
    permissions: [UserPermission.VIEW_AUCTION] as PermissionCondition,
});

const route = useRoute();
const toast = useToast();
const session = useSession();
const auctionId = computed(() => Number(route.params.id));
const canJoin = computed(() => hasPermission(session.value?.permissions, UserPermission.JOIN_AUCTION));

// REST로 받은 초기 값. 소켓이 연결되면 소켓 값이 우선한다.
const detail = ref<AuctionResponse | null>(null);
const initialRanking = ref<AuctionRanking | null>(null);
const detailPending = ref<boolean>(true);

const fetchDetail = async () => {
    const req = await $API.getAuction({ path: { auction_id: auctionId.value } });
    if (req.error) return false;
    detail.value = req.data.data;
    return true;
};
const fetchRanking = async () => {
    const req = await $API.getAuctionRanking({ path: { auction_id: auctionId.value } });
    if (!req.error) initialRanking.value = req.data.data;
};

await fetchDetail();
if (detail.value) await fetchRanking();
detailPending.value = false;

// 종료·취소된 경매는 더 바뀌지 않으므로 소켓을 연결하지 않는다.
const socketEnabled = computed(() => !!detail.value && !isAuctionFinished(detail.value.status));
const { auction: socketAuction, ranking: socketRanking } = useAuctionSocket(auctionId, socketEnabled);

const auction = computed(() => socketAuction.value ?? detail.value);
const ranking = computed(() => socketRanking.value ?? initialRanking.value);
const rankingItems = computed(() => ranking.value?.ranking ?? []);
const leader = computed(() => rankingItems.value[0] ?? null);
const highest = computed(() => leader.value?.amount ?? auction.value?.highest_bid ?? null);
const myEntry = computed(() => rankingItems.value.find((i) => i.bidder_id === session.value?.id) ?? null);

// 소켓이 종료 상태를 알려주면 REST 값도 맞춰 두어, 다음 진입 시 소켓을 다시 열지 않게 한다.
watch(
    () => socketAuction.value?.status,
    (value) => {
        if (value && detail.value) detail.value = { ...detail.value, status: value };
    },
);

const minBid = computed(() => (auction.value ? auctionNextMinBid(auction.value, highest.value) : 0));
// 최대 변동 가격이 없으면 null(제한 없음)
const maxBid = computed(() => (auction.value ? auctionNextMaxBid(auction.value, highest.value) : null));
const step = computed(() => auction.value?.min_increment ?? 100);
const bidAmount = ref<number>(0);
const bidding = ref<boolean>(false);

// 최고가 · 설정이 바뀌어 범위를 벗어나면 금액을 범위 안으로 맞춘다.
watch(
    [minBid, maxBid],
    ([min, max]) => {
        if (bidAmount.value < min) bidAmount.value = min;
        if (max != null && bidAmount.value > max) bidAmount.value = max;
    },
    { immediate: true },
);

// 보유 포인트는 세션 값(최대 5분 전)으로 안내만 하고, 실제 판정은 서버가 한다.
const myPoint = computed(() => (canJoin.value ? (session.value?.point ?? null) : null));
const isValidBid = computed(
    () =>
        bidAmount.value >= minBid.value &&
        bidAmount.value > 0 &&
        (maxBid.value == null || bidAmount.value <= maxBid.value) &&
        (myPoint.value == null || bidAmount.value <= myPoint.value),
);
const canBid = computed(() => canJoin.value && auction.value?.status === "In_Progress");
// 입찰은 항상 최고가보다 높아야 하므로 1위가 곧 마지막 입찰자다. 1위인 동안은 다른 사람이 입찰할 때까지 다시 입찰할 수 없다.
const isLeader = computed(() => myEntry.value?.rank === 1);

const submitBid = async () => {
    if (!isValidBid.value) return;
    bidding.value = true;
    const req = await $API.createAuctionBid({
        path: { auction_id: auctionId.value },
        body: { amount: bidAmount.value },
    });
    bidding.value = false;

    if (req.error) {
        toast.add({ title: "입찰하지 못했어요.", description: auctionErrorMessage(req.error), color: "error" });
        await fetchDetail();
        await fetchRanking();
        return;
    }
    toast.add({ title: "입찰했어요!", description: "낙찰되면 그때 포인트가 차감돼요.", color: "success" });
};
</script>

<template>
    <KaraokeHeader to="/auction" :title="auction?.name ?? '포인트 경매'" />

    <div class="flex-1 flex flex-col items-center justify-center text-ui-p1 opacity-50" v-if="detailPending">
        <UIcon name="i-ph-spinner-gap" class="text-h2 mb-1.5 animate-spin" />
        불러오는 중..
    </div>

    <div class="flex-1 flex flex-col items-center justify-center text-ui-p1 opacity-50" v-else-if="!auction">
        <UIcon name="i-ph-smiley-sad-thin" class="text-h2 mb-1.5" />
        경매를 찾지 못했어요.
    </div>

    <div class="flex flex-col gap-3 pb-6" v-else>
        <!-- 종료 · 취소: 결과만 표시 -->
        <AuctionResult v-if="isAuctionFinished(auction.status)" :auction="auction" />
        <!-- 진행 중 · 대기: 상태 + 입찰 -->
        <template v-else>
            <AuctionStatusPanel :auction="auction" :leader="leader" />

            <div
                v-if="myEntry"
                class="rounded-2xl light:bg-primary/10 dark:bg-primary/20 px-5 py-3 flex items-center justify-between"
            >
                <p class="text-p2">내 순위 <span class="font-bold">{{ myEntry.rank }}위</span></p>
                <p class="text-p2 font-bold">{{ myEntry.amount.toLocaleString() }}P</p>
            </div>

            <div
                v-if="canBid && isLeader"
                class="rounded-2xl light:bg-default dark:bg-muted p-6 flex flex-col items-center text-center"
            >
                <UIcon name="i-ph-crown-simple-fill" class="text-h4 text-primary mb-2" />
                <p class="text-p1 font-bold">지금 1위예요</p>
                <p class="text-ui-p2 light:text-black/50 dark:text-white/50 mt-1">
                    다른 사람이 입찰하면 다시 입찰할 수 있어요
                </p>
            </div>
            <BidForm
                v-else-if="canBid"
                v-model:amount="bidAmount"
                :min-bid="minBid"
                :max-bid="maxBid"
                :step="step"
                :my-point="myPoint"
                :is-valid="isValidBid"
                :bidding="bidding"
                @submit="submitBid"
            />
            <p
                class="text-ui-p2 text-center light:text-black/45 dark:text-white/40 my-2"
                v-else-if="auction.status === 'In_Progress' && myPoint == null"
            >
                입찰 권한이 없어 순위만 볼 수 있어요.
            </p>
        </template>

        <!-- 순위: 종료 후에도 최종 순위를 보여준다 -->
        <RankingList :items="rankingItems" :my-user-id="session?.id ?? null" />
    </div>
</template>
