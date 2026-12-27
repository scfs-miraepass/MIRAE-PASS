<script setup lang="ts">
import type { AuctionRankingItem } from "@miraepass/api-client";
import { auctionUserLabel } from "@/utils/auction";

const props = withDefaults(
    defineProps<{
        items: AuctionRankingItem[];
        limit?: number;
        myUserId?: number | null;
    }>(),
    { limit: 10, myUserId: null },
);

const visible = computed(() => props.items.slice(0, props.limit));
const rankIcon = (rank: number) => (rank === 1 ? "🥇" : rank === 2 ? "🥈" : rank === 3 ? "🥉" : null);
</script>

<template>
    <div class="rounded-2xl light:bg-default dark:bg-muted p-5 flex flex-col">
        <div class="flex items-center justify-between mb-3">
            <p class="text-p1 font-bold">실시간 순위</p>
            <p class="text-ui-p2 light:text-black/50 dark:text-white/50">{{ items.length }}명 참여</p>
        </div>
        <p class="text-ui-p2 light:text-black/50 dark:text-white/50 text-center py-6" v-if="visible.length <= 0">
            아직 입찰이 없어요
        </p>
        <TransitionGroup v-else tag="div" name="rank" class="relative flex flex-col gap-y-3">
            <div
                v-for="item in visible"
                :key="item.bidder_id"
                class="flex items-center justify-between rounded-xl px-3 py-2 -mx-3"
                :class="{ 'light:bg-primary/10 dark:bg-primary/20': item.bidder_id === myUserId }"
            >
                <div class="flex items-center gap-2.5 min-w-0">
                    <p class="w-7 text-center shrink-0" :class="rankIcon(item.rank) ? 'text-p0 tossface' : 'text-p2 light:text-black/50 dark:text-white/50 font-semibold'">
                        {{ rankIcon(item.rank) ?? item.rank }}
                    </p>
                    <p class="text-p2 truncate">
                        {{ auctionUserLabel(item.bidder) }}
                        <span class="text-ui-p2 text-primary ml-1" v-if="item.bidder_id === myUserId">나</span>
                    </p>
                </div>
                <p class="text-p2 font-bold shrink-0">{{ item.amount.toLocaleString() }}P</p>
            </div>
        </TransitionGroup>
        <p class="text-ui-p2 light:text-black/50 dark:text-white/50 text-center mt-3" v-if="items.length > visible.length">
            상위 {{ visible.length }}명만 보여요
        </p>
    </div>
</template>

<style scoped>
.rank-enter-active,
.rank-move {
    transition: all 0.3s ease;
}
.rank-leave-active {
    transition: all 0.2s ease;
    position: absolute;
    width: 100%;
}
.rank-enter-from {
    opacity: 0;
    transform: translateY(-12px);
}
.rank-leave-to {
    opacity: 0;
}
</style>
