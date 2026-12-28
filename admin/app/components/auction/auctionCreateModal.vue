<script setup lang="ts">
import { auctionErrorMessage } from "@/utils/auction";

const emit = defineEmits(["close", "create"]);
const toast = useToast();

const open = ref<boolean>(true);
const loading = ref<boolean>(false);

const form = ref({
    name: "",
    description: "",
    startPrice: 0,
    minIncrement: 100,
    // 비워 두면 최대 변동 가격 없음(제한 없음). 숫자 입력을 비우면 빈 문자열이 들어오므로 함께 허용한다.
    maxIncrement: "" as number | "",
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
    if (form.value.startPrice < 0) {
        toast.add({ title: "시작 가격을 확인해주세요.", description: "0 이상이어야 합니다.", color: "error" });
        return;
    }
    if (form.value.minIncrement < 1) {
        toast.add({ title: "최소 변동 가격을 확인해주세요.", description: "1 이상이어야 합니다.", color: "error" });
        return;
    }
    if (maxIncrement.value != null && maxIncrement.value < form.value.minIncrement) {
        toast.add({ title: "최대 변동 가격을 확인해주세요.", description: "최소 변동 가격 이상이어야 합니다.", color: "error" });
        return;
    }

    loading.value = true;
    const req = await $API.createAuction({
        body: {
            name: form.value.name,
            description: form.value.description.trim() || null,
            start_price: form.value.startPrice,
            min_increment: form.value.minIncrement,
            max_increment: maxIncrement.value,
        },
    });

    if (req.error) {
        toast.add({ title: "문제가 발생했습니다.", description: auctionErrorMessage(req.error), color: "error" });
        loading.value = false;
        return;
    }

    toast.add({ title: "정상적으로 처리되었습니다.", description: "경매 물품이 등록되었습니다. 목록에서 '시작'을 눌러 경매를 시작하세요.", color: "success" });
    open.value = false;
    emit("create");
};
</script>

<template>
    <UModal
        title="경매 물품 등록"
        description="물품을 대기 상태로 등록합니다. 설정은 진행 중에도 바꿀 수 있습니다."
        v-model:open="open"
        :close="false"
        :dismissible="!loading"
    >
        <template #body>
            <form @submit.prevent="onSubmit" class="space-y-4">
                <UFormField label="물품 이름" name="name" required>
                    <UInput v-model="form.name" maxlength="50" placeholder="예: 치킨 기프티콘" class="w-full" />
                </UFormField>
                <UFormField label="설명" name="description" description="선택 사항, 최대 200자">
                    <UTextarea v-model="form.description" :maxlength="200" :rows="3" class="w-full" />
                </UFormField>
                <div class="flex gap-4">
                    <UFormField label="시작 가격" name="start_price" class="flex-1" description="첫 입찰은 이 금액 이상">
                        <UInput v-model.number="form.startPrice" type="number" min="0" step="100" class="w-full" />
                    </UFormField>
                    <UFormField label="최소 변동 가격" name="min_increment" class="flex-1" description="다음 입찰은 최고가 + 이 금액 이상">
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
            </form>
        </template>
        <template #footer>
            <div class="flex justify-end gap-2 w-full">
                <UButton label="취소" color="neutral" variant="ghost" :disabled="loading" @click="open = false" />
                <UButton label="등록" color="primary" :loading="loading" @click="onSubmit" />
            </div>
        </template>
    </UModal>
</template>
