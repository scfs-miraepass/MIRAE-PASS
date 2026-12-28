<script setup lang="ts">
import type { AuctionRankingItem, AuctionResponse } from "@miraepass/api-client";
import { auctionNextMaxBid, auctionNextMinBid, auctionStatusColor, auctionStatusLabel, auctionUserLabel } from "@/utils/auction";

const props = defineProps<{
    auction: AuctionResponse;
    leader: AuctionRankingItem | null;
}>();

const highest = computed(() => props.leader?.amount ?? props.auction.highest_bid ?? null);
const nextMinBid = computed(() => auctionNextMinBid(props.auction, highest.value));
const nextMaxBid = computed(() => auctionNextMaxBid(props.auction, highest.value));
</script>

<template>
    <div class="rounded-2xl light:bg-default dark:bg-muted p-5 flex flex-col items-center text-center">
        <UBadge :color="auctionStatusColor(auction.status)" variant="subtle" class="rounded-full mb-3">
            {{ auctionStatusLabel(auction.status) }}
        </UBadge>
        <p class="text-p0 font-bold">{{ auction.name }}</p>
        <p class="text-ui-p2 light:text-black/50 dark:text-white/50 mt-1 whitespace-pre-line" v-if="auction.description">
            {{ auction.description }}
        </p>

        <template v-if="auction.status === 'Pending'">
            <p class="text-ui-p2 light:text-black/50 dark:text-white/50 mt-4">시작 가격</p>
            <p class="text-h5 font-bold my-1">{{ auction.start_price.toLocaleString() }}P</p>
            <p class="text-ui-p2 light:text-black/50 dark:text-white/50">관리자가 시작하면 입찰할 수 있어요</p>
        </template>
        <template v-else>
            <p class="text-ui-p2 light:text-black/50 dark:text-white/50 mt-4">현재 최고가</p>
            <div class="flex items-center gap-1.5 text-h5 font-bold my-1">
                <UIcon name="i-ph-crown-simple-fill" v-if="highest != null" />
                <template v-if="highest != null">{{ highest.toLocaleString() }}P</template>
                <template v-else>입찰 없음</template>
            </div>
            <p class="text-ui-p2 light:text-black/50 dark:text-white/50" v-if="leader">
                {{ auctionUserLabel(leader.bidder) }} 최고가
            </p>
            <p class="text-ui-p2 light:text-black/50 dark:text-white/50 mt-2" v-if="auction.status === 'In_Progress'">
                다음 입찰은 {{ nextMinBid.toLocaleString() }}P 이상 · {{ auction.min_increment.toLocaleString() }}P 단위
                <template v-if="nextMaxBid != null"><br />한 번에 {{ nextMaxBid.toLocaleString() }}P까지 입찰할 수 있어요</template>
            </p>
        </template>
    </div>
</template>
