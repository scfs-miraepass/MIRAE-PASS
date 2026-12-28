<script setup lang="ts">
const amount = defineModel<number>("amount", { required: true });
const props = defineProps<{
    minBid: number;
    maxBid: number | null;
    step: number;
    myPoint: number | null;
    isValid: boolean;
    bidding: boolean;
}>();
defineEmits<{ submit: [] }>();

// 최대 입찰 금액이 있으면 한 단계 더 올렸을 때 넘지 않는 경우에만 올릴 수 있다.
const canIncrease = computed(() => props.maxBid == null || amount.value + props.step <= props.maxBid);

const increase = () => {
    if (!canIncrease.value) return;
    amount.value += props.step;
};
const decrease = () => {
    amount.value = Math.max(props.minBid, amount.value - props.step);
};
</script>

<template>
    <div class="rounded-2xl light:bg-default dark:bg-muted p-6 flex flex-col">
        <div class="flex flex-col items-center justify-center">
            <div class="flex items-center">
                <span class="text-h2 font-bold">{{ amount.toLocaleString() }}</span>
                <span class="text-h4">P</span>
            </div>
            <p class="text-ui-p2 mt-2 light:text-black/45 dark:text-white/40" v-if="myPoint != null">
                보유 {{ myPoint.toLocaleString() }}P · 낙찰될 때만 차감돼요
            </p>

            <div class="space-x-3 mt-5">
                <UButton
                    icon="i-ph-plus"
                    variant="subtle"
                    size="xl"
                    class="rounded-lg"
                    :disabled="!canIncrease"
                    @click="increase"
                />
                <UButton
                    icon="i-ph-minus"
                    color="error"
                    variant="subtle"
                    size="xl"
                    class="rounded-lg"
                    :disabled="amount <= minBid"
                    @click="decrease"
                />
            </div>
        </div>

        <p class="text-ui-p2 light:text-black/50 dark:text-white/50 text-center my-4">
            <template v-if="maxBid != null">
                {{ minBid.toLocaleString() }}P ~ {{ maxBid.toLocaleString() }}P 사이, {{ step.toLocaleString() }}P 단위로 입찰할 수
                있어요
            </template>
            <template v-else>{{ minBid.toLocaleString() }}P 이상, {{ step.toLocaleString() }}P 단위로 입찰할 수 있어요</template>
        </p>
        <UButton
            class="rounded-2xl justify-center flex py-4.5 transition-opacity"
            :disabled="!isValid"
            :loading="bidding"
            @click="$emit('submit')"
        >
            <p class="text-p0">입찰하기</p>
        </UButton>
    </div>
</template>
