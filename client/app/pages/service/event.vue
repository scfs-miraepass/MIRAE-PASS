<script setup lang="ts">
import type { User } from "@miraepass/api-client";

definePageMeta({
    middleware: [
        (to, from) => {
            const userData = useState<User | undefined>("system.user-select.uesr");
            if (!userData.value) {
                return navigateTo("/", { replace: true });
            }
            // 운영할 이벤트를 아직 고르지 않았으면(앱 재실행 등) 이벤트 선택 화면으로 보낸다.
            const selectedEvent = useSelectedEvent();
            if (!selectedEvent.value) {
                return navigateTo("/service/event_setup", { replace: true });
            }
        },
    ],
    permissions: [UserPermission.MANAGE_EVENT],
});

const userData = useState<User>("system.user-select.uesr");
const selectedEvent = useSelectedEvent();
const toast = useToast();

// 키에 이벤트 · 학생 ID를 넣어 다른 학생으로 다시 들어왔을 때 이전 조회 결과(참여 여부 · 메모)가 재사용되지 않게 한다.
const { data: participation, status, error, refresh } = useAsyncData(
    `event.participation.${selectedEvent.value!.id}.${userData.value.id}`,
    async (_nuxtApp, { signal }) => {
        const req = await $API.getEventParticipation({
            path: { event_id: selectedEvent.value!.id, user_id: userData.value.id! },
            signal,
        });
        if (req.error) throw createError({ statusCode: req.response?.status ?? 503 });
        return req.data.data;
    },
    { server: false },
);
const loading = computed(() => status.value === "idle" || status.value === "pending");
const participated = computed(() => participation.value?.participated === true);

// 기록에 남길 메모 (선택, 서버 EventParticipationCreate와 같은 최대 길이)
const EVENT_MEMO_MAX_LENGTH = 100;
const memo = ref("");

const isRecording = ref(false);
const goBack = () => navigateTo("/system/userSelect?a=event-guestbook", { replace: true });

const record = async () => {
    if (isRecording.value || participated.value) return;
    isRecording.value = true;

    const req = await $API.recordEventParticipation({
        path: { event_id: selectedEvent.value!.id },
        body: { user_id: userData.value.id!, memo: memo.value.trim() || null },
    });
    isRecording.value = false;

    if (req.error) {
        if (req.response?.status === 409) {
            toast.add({ title: "기록 실패", description: "이미 방명록에 기록된 학생이에요.", color: "error" });
        } else {
            toast.add({ title: "기록 실패", description: apiErrorMessage(req.error), color: "error" });
        }
        // 다른 담당자가 먼저 기록했을 수 있으니 화면의 참여 여부를 다시 맞춘다.
        await refresh();
        return;
    }

    toast.add({ title: "기록 완료", description: `${userData.value.name}님의 참여를 기록했어요.`, color: "success" });
    // 선택 이벤트의 참여자 수도 함께 올려 홈 · 목록 화면과 어긋나지 않게 한다.
    if (selectedEvent.value) {
        selectedEvent.value = { ...selectedEvent.value, participant_count: selectedEvent.value.participant_count + 1 };
    }
    goBack();
};
</script>

<template>
    <div class="flex-1 overflow-hidden flex flex-col relative">
        <div class="flex-1 flex flex-col">
            <div class="flex-1 flex flex-col">
                <div class="mt-24">
                    <p class="text-p0 light:text-black/70 dark:text-white/70 font-normal">
                        <span class="font-bold light:text-black dark:text-white">{{ userData.name }}</span>
                        {{ userData.type == "student" ? "학생" : "선생님" }}은
                    </p>
                    <p class="text-p0 light:text-black/70 dark:text-white/70 font-normal">
                        <span class="font-bold light:text-black dark:text-white">{{ selectedEvent?.name }}</span>
                        방명록에
                    </p>
                </div>

                <div class="flex flex-col items-center mt-25" aria-live="polite">
                    <template v-if="loading">
                        <USkeleton class="size-25 rounded-full light:bg-elevated dark:bg-accented/50" />
                        <USkeleton class="mt-3 h-6 w-40 rounded-full light:bg-elevated dark:bg-accented/50" />
                    </template>
                    <template v-else-if="error">
                        <UIcon name="i-ph-wifi-slash-thin" class="text-h1 opacity-50" aria-hidden="true" />
                        <p class="text-p0 mt-2 opacity-50">참여 여부를 확인하지 못했어요.</p>
                        <UButton color="neutral" variant="subtle" size="lg" class="mt-3" @click="refresh()">다시 시도</UButton>
                    </template>
                    <template v-else-if="participated">
                        <span class="flex size-25 items-center justify-center rounded-full bg-primary/10 text-primary" aria-hidden="true">
                            <UIcon name="i-ph-check-circle-fill" class="size-16" />
                        </span>
                        <p class="text-p0 mt-3 font-bold">이미 기록되어 있어요</p>
                        <p v-if="participation?.participated_at" class="text-ui-p2 mt-1 light:text-black/50 dark:text-white/50">
                            {{ eventTimeLabel(participation.participated_at) }} 참여
                        </p>
                        <p
                            v-if="participation?.memo"
                            class="mt-3 flex max-w-full items-start gap-1 rounded-xl px-3 py-2 text-ui-p2 light:bg-black/5 dark:bg-white/10"
                        >
                            <UIcon name="i-ph-note-pencil" class="mt-0.5 shrink-0" aria-hidden="true" />
                            <span class="break-all">{{ participation.memo }}</span>
                        </p>
                    </template>
                    <template v-else>
                        <span class="flex size-25 items-center justify-center rounded-full light:bg-black/5 dark:bg-white/10 light:text-black/40 dark:text-white/40" aria-hidden="true">
                            <UIcon name="i-ph-circle-dashed" class="size-16" />
                        </span>
                        <p class="text-p0 mt-3 font-bold">아직 기록이 없어요</p>
                        <p class="text-ui-p2 mt-1 light:text-black/50 dark:text-white/50">참여를 기록할까요?</p>
                    </template>
                </div>
            </div>

            <!-- 메모 입력 (아직 기록하지 않은 경우에만) -->
            <UInput
                v-if="!loading && !error && !participated"
                v-model="memo"
                type="text"
                placeholder="메모 (선택)"
                :maxlength="EVENT_MEMO_MAX_LENGTH"
                icon="i-ph-note-pencil"
                size="xl"
                class="mb-3 w-full"
                :ui="{ base: 'rounded-xl' }"
                :disabled="isRecording"
            />
            <p class="text-ui-p2 mb-5 flex items-center justify-center light:text-black/50 dark:text-white/50">
                <UIcon name="i-ph-warning" class="mr-1" aria-hidden="true" />
                한 학생은 이벤트마다 한 번만 기록할 수 있어요.
            </p>
            <div class="space-y-3 mb-3">
                <UButton
                    v-if="!participated"
                    class="rounded-2xl justify-center flex py-4.5 transition-opacity w-full"
                    :disabled="loading || !!error || isRecording"
                    :loading="isRecording"
                    @click="record"
                >
                    <p class="text-p0">{{ !isRecording ? "참여 기록하기" : "처리중.." }}</p>
                </UButton>
                <UButton
                    :color="participated ? 'primary' : 'error'"
                    :variant="participated ? 'solid' : 'soft'"
                    class="rounded-2xl justify-center flex py-4.5 transition-opacity w-full"
                    :disabled="isRecording"
                    @click="goBack"
                >
                    <p class="text-p0">{{ participated ? "다음 학생 확인하기" : "취소" }}</p>
                </UButton>
            </div>
        </div>
    </div>
</template>
