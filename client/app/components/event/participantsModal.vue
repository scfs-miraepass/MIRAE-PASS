<script setup lang="ts">
import type { EventParticipant, EventResponse } from "@miraepass/api-client";

// 이벤트 방명록에 기록된 학생 명단을 보여주는 모달
const props = defineProps<{
    event: EventResponse;
}>();
const open = defineModel<boolean>("open", { required: true });

const participants = ref<EventParticipant[]>([]);
const { status, error, refresh } = useAsyncData(
    `event.participants.${props.event.id}`,
    async (_nuxtApp, { signal }) => {
        const req = await $API.listEventParticipants({ path: { event_id: props.event.id }, signal });
        if (req.error) throw createError({ statusCode: req.response?.status ?? 503 });
        participants.value = req.data.data;
        return true;
    },
    { server: false },
);
const loading = computed(() => status.value === "idle" || status.value === "pending");

// 학년 · 반 표시 (교사 등 반이 없으면 유저 종류만)
const classLabel = (p: EventParticipant) =>
    p.user ? (p.user.number ? `${p.user.grade}학년 ${p.user.number}반` : p.user.type === "teacher" ? "교사" : "") : "삭제된 유저";
</script>

<template>
    <UModal v-model:open="open" :title="event.name" description="방명록에 기록된 학생 명단">
        <template #content>
            <div class="flex max-h-[80vh] flex-col p-5">
                <div class="flex items-start justify-between gap-3">
                    <div class="min-w-0">
                        <p class="truncate text-p1 font-bold">{{ event.name }}</p>
                        <p class="mt-0.5 text-ui-p2 light:text-black/50 dark:text-white/50">
                            방명록 · {{ participants.length.toLocaleString() }}명 참여
                        </p>
                    </div>
                    <UButton
                        color="neutral"
                        variant="ghost"
                        icon="i-ph-x-bold"
                        aria-label="닫기"
                        class="shrink-0 rounded-xl p-2"
                        size="lg"
                        @click="open = false"
                    />
                </div>

                <div class="mt-3 min-h-40 flex-1 overflow-y-auto rounded-2xl light:bg-black/3 dark:bg-white/5">
                    <div v-if="loading" role="status" aria-label="명단을 불러오는 중입니다." class="py-1">
                        <div v-for="i in 4" :key="i" class="flex items-center gap-3 px-4 py-2.5">
                            <USkeleton class="size-9 shrink-0 rounded-full light:bg-elevated dark:bg-accented/50" />
                            <div class="flex-1">
                                <USkeleton class="mb-1.5 h-4 w-2/5 rounded-full light:bg-elevated dark:bg-accented/50" />
                                <USkeleton class="h-3 w-24 rounded-full light:bg-elevated dark:bg-accented/50" />
                            </div>
                        </div>
                    </div>
                    <div v-else-if="error" role="alert" class="flex h-40 flex-col items-center justify-center gap-2 text-center">
                        <UIcon name="i-ph-wifi-slash-thin" class="text-h3 opacity-50" aria-hidden="true" />
                        <p class="text-ui-p2 opacity-50">명단을 불러오지 못했어요.</p>
                        <UButton color="neutral" variant="subtle" size="sm" @click="refresh()">다시 시도</UButton>
                    </div>
                    <div v-else-if="!participants.length" class="flex h-40 flex-col items-center justify-center text-ui-p2 opacity-50">
                        <UIcon name="i-ph-notebook-thin" class="mb-1 text-h3" aria-hidden="true" />
                        아직 참여한 학생이 없어요.
                    </div>
                    <ul v-else class="py-1">
                        <li v-for="p in participants" :key="p.user_id" class="flex items-center gap-3 px-4 py-2.5">
                            <span class="flex size-9 shrink-0 items-center justify-center rounded-full bg-primary/10 text-primary" aria-hidden="true">
                                <UIcon name="i-ph-check-bold" class="size-4" />
                            </span>
                            <span class="min-w-0 flex-1">
                                <span class="flex items-baseline gap-1.5">
                                    <span class="truncate text-p2 font-bold">{{ p.user?.name ?? `ID ${p.user_id}` }}</span>
                                    <span class="shrink-0 text-p3 light:text-black/50 dark:text-white/50">{{ classLabel(p) }}</span>
                                </span>
                                <span class="block text-p3 light:text-black/50 dark:text-white/50">
                                    {{ eventTimeLabel(p.participated_at) }}
                                </span>
                                <span v-if="p.memo" class="mt-0.5 flex items-start gap-1 text-p3 light:text-black/70 dark:text-white/70">
                                    <UIcon name="i-ph-note-pencil" class="mt-0.5 shrink-0" aria-hidden="true" />
                                    <span class="break-all">{{ p.memo }}</span>
                                </span>
                            </span>
                        </li>
                    </ul>
                </div>
            </div>
        </template>
    </UModal>
</template>
