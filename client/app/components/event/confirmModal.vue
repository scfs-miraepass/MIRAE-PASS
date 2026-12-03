<script setup lang="ts">
// 방명록 초기화 · 이벤트 삭제처럼 되돌릴 수 없는 동작 앞에 띄우는 확인 모달
defineProps<{
    title: string;
    description: string;
    confirmLabel: string;
    icon: string;
    loading?: boolean;
}>();

const open = defineModel<boolean>("open", { required: true });
const emit = defineEmits<{ confirm: [] }>();
</script>

<template>
    <UModal v-model:open="open" :dismissible="!loading">
        <template #content>
            <div class="p-5">
                <div class="flex items-center gap-3">
                    <span class="flex size-10 shrink-0 items-center justify-center rounded-full bg-error/10 text-error" aria-hidden="true">
                        <UIcon :name="icon" class="size-5" />
                    </span>
                    <p class="text-p1 font-bold">{{ title }}</p>
                </div>
                <p class="mt-3 text-ui-p2 light:text-black/70 dark:text-white/70">{{ description }}</p>
                <p class="mt-1 flex items-center text-ui-p2 light:text-black/50 dark:text-white/50">
                    <UIcon name="i-ph-warning" class="mr-1" aria-hidden="true" />
                    이 작업은 되돌릴 수 없어요.
                </p>
                <div class="mt-5 grid grid-cols-2 gap-2">
                    <UButton
                        color="neutral"
                        variant="soft"
                        class="justify-center rounded-2xl py-3"
                        :disabled="loading"
                        @click="open = false"
                    >
                        <p class="text-ui-p1">취소</p>
                    </UButton>
                    <UButton
                        color="error"
                        class="justify-center rounded-2xl py-3"
                        :disabled="loading"
                        :loading="loading"
                        @click="emit('confirm')"
                    >
                        <p class="text-ui-p1">{{ confirmLabel }}</p>
                    </UButton>
                </div>
            </div>
        </template>
    </UModal>
</template>
