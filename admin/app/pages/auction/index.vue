<script setup lang="ts">
import { UserPermission, type AuctionResponse } from "@miraepass/api-client";
import type { TableColumn } from "@nuxt/ui";
import { auctionLiveUrl, auctionStatusColor, auctionStatusLabel, auctionUserLabel } from "@/utils/auction";

import CreateModal from "@/components/auction/auctionCreateModal.vue";
import SettingsModal from "@/components/auction/auctionSettingsModal.vue";
import ActionModal from "@/components/auction/auctionActionModal.vue";
import DeleteModal from "@/components/auction/auctionDeleteModal.vue";

definePageMeta({
    permissions: [UserPermission.MANAGE_AUCTION],
});

const PAGE_SIZE = 20;
const page = ref<number>(1);
const maxPage = ref<number>(1);
const isCreateModalOpen = ref<boolean>(false);
const actionTarget = ref<{ action: "settings" | "start" | "close" | "cancel" | "delete"; auction: AuctionResponse } | undefined>();

const queryParams = computed(() => ({ limit: PAGE_SIZE, offset: (page.value - 1) * PAGE_SIZE }));

const { data: listResponse, pending, refresh } = await useAsyncData(
    "auction.getAuctionList",
    async (_nuxtApp, { signal }) => {
        const req = await $API.getAuctionList({ query: queryParams.value, signal });
        if (req.error || !req.data?.success || !req.response) return;
        maxPage.value = Number(req.response.headers.get("X-MAX-PAGE")) || 1;
        return req.data;
    },
    { watch: [queryParams] },
);

const auctions = computed(() => listResponse.value?.data ?? []);

// 진행 중인 경매가 있으면 다른 관리자의 조작이나 입찰이 표에 반영되도록 주기적으로 다시 불러온다.
const hasActive = computed(() => auctions.value.some((a) => a.status === "In_Progress"));
let pollInterval: ReturnType<typeof setInterval> | undefined;
watch(
    hasActive,
    (active) => {
        clearInterval(pollInterval);
        pollInterval = undefined;
        if (active) pollInterval = setInterval(() => refresh(), 5000);
    },
    { immediate: true },
);
onUnmounted(() => clearInterval(pollInterval));

const openLive = (auction: AuctionResponse) => window.open(auctionLiveUrl(auction.id!), "_blank", "noopener");

const columns = computed<TableColumn<AuctionResponse>[]>(() => {
    const UBadge = resolveComponent("UBadge");
    const UDropdownMenu = resolveComponent("UDropdownMenu");
    const UButton = resolveComponent("UButton");

    return [
        {
            accessorKey: "name",
            header: "물품",
            cell: ({ row }) =>
                h("div", { class: "min-w-40" }, [
                    h("p", { class: "font-medium" }, row.original.name),
                    row.original.description
                        ? h("p", { class: "text-xs text-muted truncate max-w-72" }, row.original.description)
                        : null,
                ]),
        },
        {
            accessorKey: "status",
            header: "상태",
            cell: ({ row }) =>
                h(UBadge, { color: auctionStatusColor(row.original.status), variant: "subtle" }, () =>
                    auctionStatusLabel(row.original.status),
                ),
        },
        { accessorKey: "start_price", header: "시작 가격", cell: ({ row }) => `${row.original.start_price.toLocaleString()} P` },
        { accessorKey: "min_increment", header: "최소 변동", cell: ({ row }) => `${row.original.min_increment.toLocaleString()} P` },
        {
            accessorKey: "max_increment",
            header: "최대 변동",
            cell: ({ row }) =>
                row.original.max_increment != null
                    ? `${row.original.max_increment.toLocaleString()} P`
                    : h("span", { class: "text-muted" }, "제한 없음"),
        },
        {
            accessorKey: "highest_bid",
            header: "현재 최고가",
            cell: ({ row }) => (row.original.highest_bid != null ? `${row.original.highest_bid.toLocaleString()} P` : "-"),
        },
        { accessorKey: "bid_count", header: "참여", cell: ({ row }) => `${row.original.bid_count}명` },
        {
            accessorKey: "winner",
            header: "낙찰",
            cell: ({ row }) => {
                if (row.original.status !== "Closed") return "-";
                if (!row.original.winner) return h("span", { class: "text-muted" }, "유찰");
                return `${auctionUserLabel(row.original.winner)} · ${(row.original.winning_amount ?? 0).toLocaleString()} P`;
            },
        },
        {
            id: "actions",
            meta: { class: { td: "text-right" } },
            cell: ({ row }) => {
                const a = row.original;
                const set = (action: NonNullable<typeof actionTarget.value>["action"]) => () => {
                    actionTarget.value = { action, auction: a };
                };
                const items = [
                    ...(a.status === "Pending" ? [{ label: "경매 시작", icon: "i-lucide-play", onSelect: set("start") }] : []),
                    ...(a.status === "In_Progress" ? [{ label: "종료 · 낙찰", icon: "i-lucide-gavel", onSelect: set("close") }] : []),
                    { label: "중계 화면 열기", icon: "i-lucide-monitor-play", onSelect: () => openLive(a) },
                    ...(a.status === "Pending" || a.status === "In_Progress"
                        ? [
                              { label: "설정 변경", icon: "i-lucide-settings-2", onSelect: set("settings") },
                              { label: "경매 취소", icon: "i-lucide-ban", color: "error" as const, onSelect: set("cancel") },
                          ]
                        : []),
                    ...(a.status === "Closed" && a.winner
                        ? []
                        : [{ label: "삭제", icon: "i-lucide-trash-2", color: "error" as const, onSelect: set("delete") }]),
                ];
                return h(
                    UDropdownMenu,
                    { content: { align: "end" }, items },
                    () =>
                        h(UButton, {
                            icon: "i-lucide-ellipsis-vertical",
                            color: "neutral",
                            variant: "ghost",
                            ui: { base: "cursor-pointer hover:bg-accented dark:hover:bg-elevated" },
                        }),
                );
            },
        },
    ];
});
</script>

<template>
    <CreateModal
        v-if="isCreateModalOpen"
        @close="isCreateModalOpen = false"
        @create="() => { isCreateModalOpen = false; refresh(); }"
    />
    <SettingsModal
        v-if="actionTarget?.action === 'settings'"
        :auction="actionTarget.auction"
        @close="actionTarget = undefined"
        @success="refresh"
    />
    <ActionModal
        v-if="actionTarget && (actionTarget.action === 'start' || actionTarget.action === 'close' || actionTarget.action === 'cancel')"
        :auction="actionTarget.auction"
        :action="actionTarget.action"
        @close="actionTarget = undefined"
        @success="refresh"
    />
    <DeleteModal
        v-if="actionTarget?.action === 'delete'"
        :auction="actionTarget.auction"
        @close="actionTarget = undefined"
        @delete="refresh"
    />

    <UDashboardPanel :ui="{ root: 'overflow-y-auto', body: 'min-h-fit' }">
        <template #header>
            <UDashboardNavbar title="포인트 경매 관리">
                <template #leading>
                    <UDashboardSidebarCollapse />
                </template>
            </UDashboardNavbar>
        </template>

        <template #body>
            <div class="flex items-center justify-between mb-4">
                <p class="text-sm text-muted">
                    물품을 등록한 뒤 '경매 시작'으로 입찰을 열고, '종료 · 낙찰'로 끝냅니다. 낙찰될 때 포인트가 차감됩니다.
                </p>
                <div class="flex items-center gap-2">
                    <UButton color="neutral" variant="outline" icon="i-lucide-refresh-cw" :loading="pending" @click="refresh()">
                        새로고침
                    </UButton>
                    <UButton color="primary" icon="i-lucide-plus" @click="isCreateModalOpen = true">물품 등록</UButton>
                </div>
            </div>

            <UTable :data="auctions" :columns="columns" :loading="pending" class="w-full" />

            <div class="flex justify-end mt-4" v-if="maxPage > 1">
                <UPagination v-model:page="page" :items-per-page="PAGE_SIZE" :total="maxPage * PAGE_SIZE" />
            </div>
        </template>
    </UDashboardPanel>
</template>
