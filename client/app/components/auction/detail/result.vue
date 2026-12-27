<script setup lang="ts">
import type { AuctionResponse } from "@miraepass/api-client";
import { auctionUserLabel } from "@/utils/auction";

defineProps<{
    auction: AuctionResponse;
}>();
</script>

<template>
    <div class="rounded-2xl light:bg-default dark:bg-muted p-5 flex flex-col items-center text-center">
        <UBadge :color="auction.status === 'Cancelled' ? 'error' : 'neutral'" variant="subtle" class="rounded-full mb-3">
            {{ auction.status === "Cancelled" ? "취소됨" : "종료" }}
        </UBadge>
        <p class="text-p0 font-bold">{{ auction.name }}</p>
        <p class="text-ui-p2 light:text-black/50 dark:text-white/50 mt-1 whitespace-pre-line" v-if="auction.description">
            {{ auction.description }}
        </p>

        <template v-if="auction.status === 'Cancelled'">
            <p class="text-ui-p1 opacity-50 mt-4">관리자가 경매를 취소했어요. 포인트는 차감되지 않아요.</p>
        </template>
        <template v-else-if="auction.winner">
            <UIcon name="i-ph-crown-simple-fill" class="text-h4 mt-4 mb-2 text-warning" />
            <p class="text-p1 font-bold">{{ auctionUserLabel(auction.winner) }}</p>
            <p class="text-ui-p2 light:text-black/50 dark:text-white/50 mt-1">
                {{ (auction.winning_amount ?? 0).toLocaleString() }}P에 낙찰
            </p>
        </template>
        <p class="text-ui-p1 opacity-50 mt-4" v-else>낙찰자 없이 종료됐어요. (유찰)</p>
    </div>
</template>
