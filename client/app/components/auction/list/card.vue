<script setup lang="ts">
import type { AuctionResponse } from "@miraepass/api-client";
import { auctionStatusColor, auctionStatusLabel, auctionUserLabel } from "@/utils/auction";

defineProps<{
    item: AuctionResponse;
}>();
defineEmits<{ click: [] }>();
</script>

<template>
    <button
        class="w-full rounded-2xl light:bg-default dark:bg-muted px-5 py-4 flex items-center justify-between gap-3 transition-all active:scale-95 active:opacity-70"
        @click="$emit('click')"
    >
        <div class="flex flex-col items-start min-w-0">
            <p class="text-p1 font-bold truncate w-full text-left">{{ item.name }}</p>
            <p class="text-ui-p2 light:text-black/50 dark:text-white/50 mt-1 truncate w-full text-left" v-if="item.description">
                {{ item.description }}
            </p>
        </div>
        <div class="flex flex-col items-end shrink-0">
            <UBadge :color="auctionStatusColor(item.status)" variant="subtle" class="rounded-full">
                {{ auctionStatusLabel(item.status) }}
            </UBadge>
            <p class="text-ui-p2 light:text-black/50 dark:text-white/50 mt-1.5">
                <template v-if="item.status === 'In_Progress' && item.highest_bid != null">
                    현재 {{ item.highest_bid.toLocaleString() }}P
                </template>
                <template v-else-if="item.status === 'In_Progress'"> 시작가 {{ item.start_price.toLocaleString() }}P </template>
                <template v-else-if="item.status === 'Closed' && item.winner">
                    {{ auctionUserLabel(item.winner) }} 낙찰
                </template>
                <template v-else-if="item.status === 'Closed'"> 유찰 </template>
                <template v-else-if="item.status === 'Cancelled'"> 취소됨 </template>
                <template v-else> 시작가 {{ item.start_price.toLocaleString() }}P </template>
            </p>
        </div>
    </button>
</template>
