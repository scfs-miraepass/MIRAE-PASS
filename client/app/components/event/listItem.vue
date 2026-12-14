<script setup lang="ts">
import type { EventResponse } from "@miraepass/api-client";

defineProps<{
    event: EventResponse;
    selected?: boolean;
}>();
defineEmits<{ select: []; participants: []; reset: []; remove: [] }>();
</script>

<template>
    <div class="flex items-center gap-1 px-2 py-1.5">
        <button
            type="button"
            class="flex min-w-0 flex-1 items-center gap-3 rounded-xl px-2 py-1.5 text-left transition-all active:scale-95 active:opacity-50 active:bg-accented focus-visible:outline-2 focus-visible:outline-primary"
            @click="$emit('select')"
        >
            <span
                class="flex size-10 shrink-0 items-center justify-center rounded-full"
                :class="selected ? 'bg-primary text-white' : 'bg-primary/10 text-primary'"
                aria-hidden="true"
            >
                <UIcon :name="selected ? 'i-ph-check-bold' : 'i-ph-notebook-fill'" class="size-5" />
            </span>
            <span class="min-w-0 flex-1">
                <span class="block truncate text-p1">{{ event.name }}</span>
                <span class="mt-0.5 block text-ui-p2 light:text-black/50 dark:text-white/50">
                    참여 {{ event.participant_count.toLocaleString() }}명 · {{ eventDateLabel(event.created_at) }}
                </span>
            </span>
        </button>
        <UButton
            color="neutral"
            variant="ghost"
            icon="i-ph-users-three"
            aria-label="참여 명단 보기"
            class="rounded-xl p-2 light:text-black/50 dark:text-white/50"
            size="lg"
            @click="$emit('participants')"
        />
        <UButton
            color="neutral"
            variant="ghost"
            icon="i-ph-arrow-counter-clockwise"
            aria-label="방명록 초기화"
            class="rounded-xl p-2 light:text-black/50 dark:text-white/50"
            size="lg"
            @click="$emit('reset')"
        />
        <UButton
            color="error"
            variant="ghost"
            icon="i-ph-trash"
            aria-label="이벤트 삭제"
            class="rounded-xl p-2"
            size="lg"
            @click="$emit('remove')"
        />
    </div>
</template>
