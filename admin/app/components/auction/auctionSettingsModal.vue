<script setup lang="ts">
import type { AuctionResponse } from "@miraepass/api-client";
import { auctionErrorMessage } from "@/utils/auction";

const { auction } = defineProps<{
    auction: AuctionResponse;
}>();
const emit = defineEmits(["close", "success"]);
const toast = useToast();

const open = ref<boolean>(true);
const loading = ref<boolean>(false);

const form = ref({
    name: auction.name,
    description: auction.description ?? "",
    startPrice: auction.start_price,
    minIncrement: auction.min_increment,
    // 비워 두면 최대 변동 가격 없음(제한 없음). 숫자 입력을 비우면 빈 문자열이 들어오므로 함께 허용한다.
    maxIncrement: (auction.max_increment ?? "") as number | "",
});

const maxIncrement = computed(() => (form.value.maxIncrement === "" ? null : form.value.maxIncrement));

watch(open, (value) => {
    if (!value) setTimeout(() => emit("close"), 200);
});

const onSubmit = async () => {
    if (form.value.name.trim().length <= 0) {
        toast.add({ title: "물품 이름을 입력해주세요.", color: "error" });
        return;
    }
    if (form.value.startPrice < 0 || form.value.minIncrement < 1) {
        toast.add({ title: "가격을 확인해주세요.", description: "시작 가격은 0 이상, 최소 변동 가격은 1 이상이어야 합니다.", color: "error" });
        return;
    }
    if (maxIncrement.value != null && maxIncrement.value < form.value.minIncrement) {
        toast.add({ title: "최대 변동 가격을 확인해주세요.", description: "최소 변동 가격 이상이어야 합니다.", color: "error" });
        return;
    }

    loading.value = true;
    // 설명은 빈 문자열을, 최대 변동 가격은 null을 보내면 지워진다. (서버 PATCH 규칙)
    const req = await $API.updateAuction({
        path: { auction_id: auction.id! },
        body: {
            name: form.value.name,
            description: form.value.description.trim(),
            start_price: form.value.startPrice,
            min_increment: form.value.minIncrement,
            max_increment: maxIncrement.value,
        },
    });

    if (req.error) {
        toast.add({ title: "설정을 바꾸지 못했습니다.", description: auctionErrorMessage(req.error), color: "error" });
        loading.value = false;
        return;
    }

    toast.add({ title: "정상적으로 처리되었습니다.", description: "경매 설정이 변경되었습니다. 보고 있는 모든 화면에 바로 반영됩니다.", color: "success" });
    open.value = false;
    emit("success");
};
</script>

<template>
    <UModal
        title="경매 설정 변경"
        :description="auction.status === 'In_Progress' ? '진행 중인 경매입니다. 시작 가격을 올려도 이미 들어온 입찰은 유지되고 다음 입찰부터 적용됩니다.' : '물품 정보와 가격 설정을 바꿉니다.'"
        v-model:open="open"
        :close="false"
        :dismissible="!loading"
    >
        <template #body>
            <form @submit.prevent="onSubmit" class="space-y-4">
                <UFormField label="물품 이름" name="name" required>
                    <UInput v-model="form.name" maxlength="50" class="w-full" />
                </UFormField>
                <UFormField label="설명" name="description" description="비워 두면 설명이 지워집니다. 최대 200자">
                    <UTextarea v-model="form.description" :maxlength="200" :rows="3" class="w-full" />
                </UFormField>
                <div class="flex gap-4">
                    <UFormField label="시작 가격" name="start_price" class="flex-1">
                        <UInput v-model.number="form.startPrice" type="number" min="0" step="100" class="w-full" />
                    </UFormField>
                    <UFormField label="최소 변동 가격" name="min_increment" class="flex-1">
                        <UInput v-model.number="form.minIncrement" type="number" min="1" step="100" class="w-full" />
                    </UFormField>
                </div>
                <UFormField
                    label="최대 변동 가격"
                    name="max_increment"
                    description="한 번에 최고가 + 이 금액까지만 입찰할 수 있습니다. 비워 두면 제한이 없습니다."
                >
                    <UInput v-model.number="form.maxIncrement" type="number" min="1" step="100" placeholder="제한 없음" class="w-full" />
                </UFormField>
                <p class="text-sm text-muted" v-if="auction.highest_bid != null">
                    현재 최고가 {{ auction.highest_bid.toLocaleString() }} P → 변경 후 다음 입찰 최소
                    {{ Math.max(form.startPrice, auction.highest_bid + form.minIncrement).toLocaleString() }} P<template
                        v-if="maxIncrement != null"
                    >
                        · 최대
                        {{
                            Math.max(
                                Math.max(form.startPrice, auction.highest_bid + form.minIncrement),
                                auction.highest_bid + maxIncrement,
                            ).toLocaleString()
                        }}
                        P
                    </template>
                </p>
            </form>
        </template>
        <template #footer>
            <div class="flex justify-end gap-2 w-full">
                <UButton label="취소" color="neutral" variant="ghost" :disabled="loading" @click="open = false" />
                <UButton label="저장" color="primary" :loading="loading" @click="onSubmit" />
            </div>
        </template>
    </UModal>
</template>
