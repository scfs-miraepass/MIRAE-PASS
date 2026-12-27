<script setup lang="ts">
import type { AuctionResponse } from "@miraepass/api-client";
import { auctionErrorMessage, auctionUserLabel } from "@/utils/auction";

// 시작 · 종료(낙찰) · 취소를 확인한 뒤 실행하는 모달. 종료는 실행 결과(낙찰자 또는 유찰)를 보여준 뒤 닫는다.
const { auction, action } = defineProps<{
    auction: AuctionResponse;
    action: "start" | "close" | "cancel";
}>();
const emit = defineEmits(["close", "success"]);
const toast = useToast();

const open = ref<boolean>(true);
const loading = ref<boolean>(false);
const result = ref<AuctionResponse | null>(null);

const copy = {
    start: {
        title: "경매를 시작할까요?",
        description: "시작하면 학생들이 바로 입찰할 수 있습니다.",
        button: "시작",
        color: "primary" as const,
    },
    close: {
        title: "경매를 종료하고 낙찰할까요?",
        description:
            "순위 1위부터 보유 포인트를 확인해 낼 수 있는 첫 사람에게 낙찰하고 그 자리에서 포인트를 차감합니다. 아무도 낼 수 없으면 유찰됩니다. 종료 후에는 되돌릴 수 없습니다.",
        button: "종료 · 낙찰",
        color: "error" as const,
    },
    cancel: {
        title: "경매를 취소할까요?",
        description: "포인트 차감 없이 경매를 끝냅니다. 취소 후에는 되돌릴 수 없습니다.",
        button: "경매 취소",
        color: "error" as const,
    },
}[action];

watch(open, (value) => {
    if (!value) setTimeout(() => emit("close"), 200);
});

const run = async () => {
    loading.value = true;
    const path = { auction_id: auction.id! };
    const req =
        action === "start"
            ? await $API.startAuction({ path })
            : action === "close"
              ? await $API.closeAuction({ path })
              : await $API.cancelAuction({ path });

    if (req.error) {
        toast.add({ title: "처리하지 못했습니다.", description: auctionErrorMessage(req.error), color: "error" });
        loading.value = false;
        return;
    }

    loading.value = false;
    emit("success");
    if (action === "close") {
        // 낙찰 결과를 보여주고 관리자가 직접 닫게 둔다.
        result.value = req.data.data;
        return;
    }
    toast.add({ title: "정상적으로 처리되었습니다.", description: action === "start" ? "경매가 시작되었습니다." : "경매가 취소되었습니다.", color: "success" });
    open.value = false;
};
</script>

<template>
    <UModal
        :title="result ? '경매 종료 결과' : `${auction.name} - ${copy.title}`"
        :description="result ? undefined : copy.description"
        :close="false"
        v-model:open="open"
        :ui="{ footer: 'justify-end' }"
        :dismissible="!loading"
    >
        <template #body v-if="result">
            <div class="space-y-2" v-if="result.winner">
                <p><span class="text-muted">낙찰자</span> — <span class="font-semibold">{{ auctionUserLabel(result.winner) }}</span></p>
                <p><span class="text-muted">낙찰 금액</span> — <span class="font-semibold text-primary">{{ (result.winning_amount ?? 0).toLocaleString() }} P</span></p>
                <p class="text-sm text-muted">낙찰자의 포인트가 차감되었습니다. (포인트 기록 종류: 포인트 경매 낙찰)</p>
            </div>
            <p v-else class="text-muted">낙찰자 없이 종료되었습니다. (유찰 — 입찰이 없었거나 모든 입찰자의 포인트가 부족했습니다)</p>
        </template>
        <template #footer>
            <template v-if="result">
                <UButton label="닫기" color="neutral" class="cursor-pointer" @click="open = false" />
            </template>
            <template v-else>
                <UButton :label="copy.button" :color="copy.color" variant="outline" class="cursor-pointer" :loading="loading" @click="run" />
                <UButton label="닫기" color="neutral" class="cursor-pointer" :disabled="loading" @click="open = false" />
            </template>
        </template>
    </UModal>
</template>
