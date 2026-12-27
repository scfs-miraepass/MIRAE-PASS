<script setup lang="ts">
import type { AuctionResponse } from "@miraepass/api-client";
import KaraokeHeader from "~/components/karaoke/header.vue";
import Card from "~/components/auction/list/card.vue";
import { useEventListener } from "@vueuse/core";
import { isAuctionFinished } from "@/utils/auction";

definePageMeta({
    permissions: [UserPermission.VIEW_AUCTION] as PermissionCondition,
});

// 서버가 진행 중 → 대기 → 종료 → 취소 순으로 정렬해 내려준다. karaoke/index.vue와 같은 무한 스크롤 패턴.
const PAGE_SIZE = 20;
const maxOffset = ref<number>(0);
const dataOffset = ref<number>(1);
const items = ref<AuctionResponse[]>([]);

const queryParams = computed(() => ({
    limit: PAGE_SIZE,
    offset: (dataOffset.value - 1) * PAGE_SIZE,
}));

const { pending, refresh } = await useAsyncData(
    "auction.list",
    async (_nuxtApp, { signal }) => {
        const req = await $API.getAuctionList({ query: queryParams.value, signal });
        if (req.error || !req.data || !req.response) return null;
        maxOffset.value = Number(req.response.headers.get("X-MAX-PAGE")) || 1;
        if (dataOffset.value === 1) items.value = req.data.data;
        else items.value.push(...req.data.data);
        return req.data;
    },
    { watch: [queryParams] },
);

const { scrollYProgress } = useScroll();
useMotionValueEvent(scrollYProgress, "change", (current) => {
    if (current < 0.85) return;
    if (pending.value || dataOffset.value >= maxOffset.value) return;
    dataOffset.value++;
});

// 상태가 수동으로 바뀌는 경매이므로, 화면으로 돌아왔을 때 첫 페이지를 다시 받아 최신 상태를 맞춘다.
const refreshFirstPage = () => {
    if (dataOffset.value === 1) refresh();
    else dataOffset.value = 1;
};
if (import.meta.client) {
    useEventListener(document, "visibilitychange", () => {
        if (document.visibilityState === "visible") refreshFirstPage();
    });
}

const groups = computed(() => {
    const active = items.value.filter((i) => i.status === "In_Progress");
    const pendingItems = items.value.filter((i) => i.status === "Pending");
    const finished = items.value.filter((i) => isAuctionFinished(i.status));
    return [
        { key: "active", title: "진행 중", items: active },
        { key: "pending", title: "대기 중", items: pendingItems },
        { key: "finished", title: "지난 경매", items: finished },
    ].filter((g) => g.items.length > 0);
});
</script>

<template>
    <KaraokeHeader to="/" title="포인트 경매" />

    <div class="flex-1 flex flex-col gap-2">
        <template v-if="pending && dataOffset === 1">
            <USkeleton v-for="i in 4" :key="i" class="w-full h-18 rounded-2xl" />
        </template>
        <div
            class="flex-1 flex flex-col items-center justify-center text-ui-p1 opacity-50 py-16"
            v-else-if="items.length <= 0"
        >
            <UIcon name="i-ph-gavel" class="text-h2 mb-1.5" />
            등록된 경매가 없어요.
        </div>
        <template v-else>
            <section v-for="group in groups" :key="group.key" class="flex flex-col gap-2 not-first:mt-3">
                <p class="text-p1 font-bold px-1">{{ group.title }}</p>
                <Card v-for="item in group.items" :key="item.id!" :item="item" @click="navigateTo(`/auction/${item.id}`)" />
            </section>
            <p class="text-ui-p2 light:text-black/50 dark:text-white/50 text-center py-4" v-if="dataOffset >= maxOffset">
                더이상 없어요
            </p>
        </template>
    </div>
</template>
