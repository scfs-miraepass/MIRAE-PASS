<script setup lang="ts">
import type { AuctionResponse } from "@miraepass/api-client";
import { auctionErrorMessage } from "@/utils/auction";

const { auction } = defineProps<{
    auction: AuctionResponse;
}>();
const open = ref<boolean>(true);
const loading = ref<boolean>(false);
const emit = defineEmits(["close", "delete"]);
const toast = useToast();

watch(open, (value) => {
    if (!value) setTimeout(() => emit("close"), 200);
});

const onDelete = async () => {
    loading.value = true;
    const req = await $API.deleteAuction({ path: { auction_id: auction.id! } });

    if (req.error) {
        toast.add({ title: "삭제하지 못했습니다.", description: auctionErrorMessage(req.error), color: "error" });
        loading.value = false;
        return;
    }

    toast.add({ title: "정상적으로 처리되었습니다.", description: "경매 물품이 삭제되었습니다.", color: "success" });
    open.value = false;
    emit("delete");
};
</script>

<template>
    <UModal
        :title="`'${auction.name}' 경매를 삭제하시겠습니까?`"
        description="입찰 기록도 함께 지워지며 되돌릴 수 없습니다. 입찰 시점에는 포인트가 차감되지 않으므로 환불할 포인트는 없습니다. (낙찰이 완료된 경매는 기록 보존을 위해 삭제할 수 없습니다)"
        :close="false"
        v-model:open="open"
        :ui="{ footer: 'justify-end' }"
        :dismissible="!loading"
    >
        <template #footer>
            <UButton label="삭제" color="error" variant="outline" class="cursor-pointer" :loading="loading" @click="onDelete" />
            <UButton label="취소" color="neutral" class="cursor-pointer" :disabled="loading" @click="open = false" />
        </template>
    </UModal>
</template>
