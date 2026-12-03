<script setup lang="ts">
import type { EventResponse } from "@miraepass/api-client";
import EventListItem from "~/components/event/listItem.vue";
import EventConfirmModal from "~/components/event/confirmModal.vue";
import EventParticipantsModal from "~/components/event/participantsModal.vue";

definePageMeta({
    permissions: [UserPermission.MANAGE_EVENT],
});

// 이벤트 이름 최대 길이 (서버 EventCreate와 동일)
const EVENT_NAME_MAX_LENGTH = 50;

const selectedEvent = useSelectedEvent();
const toast = useToast();

const events = ref<EventResponse[]>([]);
const { status, error, refresh } = useAsyncData("event.list", async (_nuxtApp, { signal }) => {
    const req = await $API.listEvents({ signal });
    if (req.error) throw createError({ statusCode: req.response?.status ?? 503 });

    events.value = req.data.data;
    // 다른 담당자가 바꿨을 수 있으니 선택 중인 이벤트의 참여자 수도 최신으로 맞춘다.
    if (selectedEvent.value) {
        selectedEvent.value = events.value.find((e) => e.id === selectedEvent.value!.id);
    }
    return true;
}, { server: false });
const loading = computed(() => status.value === "idle" || status.value === "pending");

const select = (event: EventResponse) => {
    selectedEvent.value = event;
    toast.add({ title: "이벤트 선택", description: `'${event.name}' 방명록을 운영해요.`, color: "success" });
    // replace 대신 push로 이동해 기기 뒤로가기로도 이벤트 목록으로 돌아올 수 있게 한다.
    navigateTo("/system/userSelect?a=event-guestbook");
};

// 새 이벤트 만들기
const isCreateOpen = ref(false);
const newName = ref("");
const isCreating = ref(false);
const trimmedName = computed(() => newName.value.trim());

const create = async () => {
    if (!trimmedName.value || isCreating.value) return;
    isCreating.value = true;
    const req = await $API.createEvent({ body: { name: trimmedName.value } });
    isCreating.value = false;
    if (req.error) {
        toast.add({
            title: "이벤트를 만들지 못했어요.",
            description: eventErrorMessage(req.error, "이름은 1~50자로 입력해 주세요."),
            color: "error",
        });
        return;
    }
    isCreateOpen.value = false;
    newName.value = "";
    toast.add({ title: "이벤트 생성", description: `'${req.data.data.name}' 이벤트를 만들었어요.`, color: "success" });
    await refresh();
};

// 참여 명단 보기
const participantsTarget = ref<EventResponse | null>(null);
const isParticipantsOpen = computed({
    get: () => participantsTarget.value !== null,
    set: (value) => {
        if (!value) participantsTarget.value = null;
    },
});

// 초기화 · 삭제 확인
const confirmTarget = ref<{ kind: "reset" | "remove"; event: EventResponse } | null>(null);
const isConfirmOpen = computed({
    get: () => confirmTarget.value !== null,
    set: (value) => {
        if (!value) confirmTarget.value = null;
    },
});
const isProcessing = ref(false);

const confirmText = computed(() => {
    const target = confirmTarget.value;
    if (!target) return { title: "", description: "", confirmLabel: "", icon: "" };
    const count = target.event.participant_count.toLocaleString();
    return target.kind === "reset"
        ? {
            title: "방명록 초기화",
            description: `'${target.event.name}'의 참여 기록 ${count}건을 모두 지워요. 이벤트는 그대로 남아요.`,
            confirmLabel: "초기화",
            icon: "i-ph-arrow-counter-clockwise",
        }
        : {
            title: "이벤트 삭제",
            description: `'${target.event.name}' 이벤트와 참여 기록 ${count}건을 모두 지워요.`,
            confirmLabel: "삭제",
            icon: "i-ph-trash",
        };
});

const runConfirm = async () => {
    const target = confirmTarget.value;
    if (!target || isProcessing.value) return;
    isProcessing.value = true;

    const path = { event_id: target.event.id };
    const req = target.kind === "reset" ? await $API.resetEvent({ path }) : await $API.deleteEvent({ path });
    isProcessing.value = false;

    if (req.error) {
        toast.add({
            title: target.kind === "reset" ? "초기화하지 못했어요." : "삭제하지 못했어요.",
            description: eventErrorMessage(req.error),
            color: "error",
        });
        return;
    }

    if (target.kind === "reset") {
        toast.add({ title: "방명록 초기화", description: `'${target.event.name}'의 참여 기록을 모두 지웠어요.`, color: "success" });
    } else {
        toast.add({ title: "이벤트 삭제", description: `'${target.event.name}' 이벤트를 지웠어요.`, color: "success" });
        // 운영 중이던 이벤트를 지웠으면 홈 버튼이 다시 이 화면으로 오도록 선택을 비운다.
        if (selectedEvent.value?.id === target.event.id) selectedEvent.value = undefined;
    }
    confirmTarget.value = null;
    await refresh();
};
</script>

<template>
    <div class="mb-4 flex items-center">
        <NuxtLink to="/" v-slot="{ navigate }" custom>
            <UButton
                @click="navigate()"
                color="neutral"
                variant="ghost"
                icon="i-ph-caret-left-bold"
                aria-label="홈으로"
                class="p-2 rounded-2xl hover:bg-accented active:bg-accented focus-visible:bg-accented"
                size="xl"
            />
        </NuxtLink>
        <h1 class="ml-1 text-2xl font-bold text-highlighted">이벤트 방명록</h1>
    </div>

    <p class="mb-3 px-1 text-ui-p2 light:text-black/50 dark:text-white/50">
        이벤트를 탭하면 학생을 검색해 참여 여부를 확인하고 기록할 수 있어요. 오른쪽 버튼으로 참여 명단을 보거나 방명록을 초기화 · 삭제해요.
    </p>

    <div class="flex flex-1 flex-col rounded-2xl px-0.5 py-2 light:bg-default dark:bg-muted">
        <ul v-if="events.length">
            <li v-for="event in events" :key="event.id">
                <EventListItem
                    :event="event"
                    :selected="selectedEvent?.id === event.id"
                    @select="select(event)"
                    @participants="participantsTarget = event"
                    @reset="confirmTarget = { kind: 'reset', event }"
                    @remove="confirmTarget = { kind: 'remove', event }"
                />
            </li>
        </ul>

        <div v-if="loading && !events.length" role="status" aria-label="이벤트를 불러오는 중입니다.">
            <div v-for="i in 4" :key="i" class="flex items-center gap-3 px-5 py-3">
                <USkeleton class="size-10 shrink-0 rounded-full light:bg-elevated dark:bg-accented/50" />
                <div class="flex-1">
                    <USkeleton class="mb-1.5 h-4.5 w-3/5 rounded-full light:bg-elevated dark:bg-accented/50" />
                    <USkeleton class="h-3.5 w-24 rounded-full light:bg-elevated dark:bg-accented/50" />
                </div>
            </div>
        </div>
        <div
            v-else-if="error"
            role="alert"
            class="flex flex-col items-center justify-center gap-3 px-5 py-6 text-center"
            :class="{ 'flex-1': !events.length }"
        >
            <UIcon name="i-ph-wifi-slash-thin" class="text-h2 opacity-50" aria-hidden="true" />
            <p class="text-ui-p1 opacity-50">
                {{ error.statusCode === 403 ? "이벤트 방명록을 관리할 권한이 없어요." : "이벤트 목록을 불러오지 못했어요." }}
            </p>
            <UButton v-if="error.statusCode !== 403" color="neutral" variant="subtle" size="lg" @click="refresh()">다시 시도</UButton>
        </div>
        <div v-else-if="!events.length" class="flex flex-1 flex-col items-center justify-center py-10 text-center text-ui-p1 opacity-50">
            <UIcon name="i-ph-notebook-thin" class="mb-1.5 text-h2" aria-hidden="true" />
            아직 이벤트가 없어요.<br />아래 버튼으로 첫 이벤트를 만들어 보세요.
        </div>
    </div>

    <UButton class="mt-3 flex w-full justify-center rounded-2xl py-4.5" :disabled="loading" @click="isCreateOpen = true">
        <UIcon name="i-ph-plus-bold" class="mr-1" aria-hidden="true" />
        <p class="text-p0">새 이벤트 만들기</p>
    </UButton>

    <UModal v-model:open="isCreateOpen" :dismissible="!isCreating">
        <template #content>
            <form class="p-5" @submit.prevent="create">
                <p class="text-p1 font-bold">새 이벤트 만들기</p>
                <p class="mt-1 text-ui-p2 light:text-black/50 dark:text-white/50">
                    만든 이벤트는 권한이 있는 모든 담당자에게 보여요.
                </p>
                <UInput
                    v-model="newName"
                    class="mt-4 w-full"
                    size="xl"
                    placeholder="이벤트 이름 (예: 2026 과학의 날 부스)"
                    :maxlength="EVENT_NAME_MAX_LENGTH"
                    autofocus
                />
                <p class="mt-1 text-right text-ui-p2 light:text-black/50 dark:text-white/50">
                    {{ newName.length }} / {{ EVENT_NAME_MAX_LENGTH }}
                </p>
                <div class="mt-4 grid grid-cols-2 gap-2">
                    <UButton
                        type="button"
                        color="neutral"
                        variant="soft"
                        class="justify-center rounded-2xl py-3"
                        :disabled="isCreating"
                        @click="isCreateOpen = false"
                    >
                        <p class="text-ui-p1">취소</p>
                    </UButton>
                    <UButton
                        type="submit"
                        class="justify-center rounded-2xl py-3"
                        :disabled="!trimmedName || isCreating"
                        :loading="isCreating"
                    >
                        <p class="text-ui-p1">만들기</p>
                    </UButton>
                </div>
            </form>
        </template>
    </UModal>

    <EventParticipantsModal
        v-if="participantsTarget"
        v-model:open="isParticipantsOpen"
        :event="participantsTarget"
    />

    <EventConfirmModal
        v-model:open="isConfirmOpen"
        :title="confirmText.title"
        :description="confirmText.description"
        :confirm-label="confirmText.confirmLabel"
        :icon="confirmText.icon"
        :loading="isProcessing"
        @confirm="runConfirm"
    />
</template>
