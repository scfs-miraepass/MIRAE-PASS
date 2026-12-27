<script setup lang="ts">
import type { User } from "@miraepass/api-client";

definePageMeta({
    middleware: [
        (to, from) => {
            const userData = useState<User | undefined>("system.user-select.uesr");
            if (!userData.value) {
                return navigateTo("/", { replace: true });
            }
        },
    ],
    permissions: [UserPermission.GRANT_ONCE_POINT] as PermissionCondition,
});

// 서버 `POINT_ONCE_AMOUNTS`와 같은 값. 금액은 이 둘 중 하나로 고정된다.
const POINT_ONCE_AMOUNTS = [3000, 5000] as const;
type PointOnceAmount = (typeof POINT_ONCE_AMOUNTS)[number];
// 서버 `POINT_ONCE_MEMO_MAX_LENGTH`와 같은 값
const POINT_ONCE_MEMO_MAX_LENGTH = 100;

const userData = useState<User>("system.user-select.uesr");
const toast = useToast();
const targetLabel = computed(() => (userData.value.type == "student" ? "학생" : "선생님"));

// 키에 유저 ID를 넣어 다른 유저로 다시 들어왔을 때 이전 조회 결과(지급 여부)가 재사용되지 않게 한다.
const { data: status, status: fetchStatus, error, refresh } = useAsyncData(
    `point.once.${userData.value.id}`,
    async (_nuxtApp, { signal }) => {
        const req = await $API.getPointOnceGrant({ path: { target_user_id: userData.value.id! }, signal });
        if (req.error) throw createError({ statusCode: req.response?.status ?? 503 });
        return req.data.data;
    },
    { server: false },
);
const loading = computed(() => fetchStatus.value === "idle" || fetchStatus.value === "pending");
const granted = computed(() => status.value?.granted === true);

const amount = ref<PointOnceAmount | null>(null);
const memo = ref("");
const isConfirm = ref(false);
const isGranting = ref(false);

const backUrl = "/system/userSelect?a=grant-point-once";
const goBack = () => navigateTo(backUrl, { replace: true });

const grant = async () => {
    if (isGranting.value || granted.value || amount.value === null) return;
    isGranting.value = true;

    const req = await $API.createPointOnceGrant({
        body: { target_user_id: userData.value.id!, amount: amount.value, memo: memo.value.trim() || null },
    });
    isGranting.value = false;

    if (req.error) {
        if (req.response?.status === 409) {
            toast.add({ title: "지급 실패", description: "이미 1회 한정 포인트를 받은 유저예요.", color: "error" });
        } else {
            toast.add({ title: "지급 실패", description: apiErrorMessage(req.error), color: "error" });
        }
        // 다른 담당자가 먼저 지급했을 수 있으니 화면의 지급 여부를 다시 맞춘다.
        isConfirm.value = false;
        await refresh();
        return;
    }

    toast.add({
        title: "지급 완료",
        description: `${userData.value.name}님에게 ${amount.value.toLocaleString()}P를 지급했어요.`,
        color: "success",
    });
    goBack();
};
</script>

<template>
    <div class="flex-1 overflow-hidden flex flex-col relative">
        <div class="flex items-center mb-4 z-10">
            <UButton
                :disabled="isGranting"
                @click="goBack"
                color="neutral"
                variant="ghost"
                icon="i-ph-caret-left-bold"
                class="p-2 rounded-2xl hover:bg-accented active:bg-accented focus-visible:bg-accented"
                size="xl"
            />
        </div>
        <div class="flex-1 flex flex-col">
            <div class="flex-1 flex flex-col">
                <div class="mt-6">
                    <p class="text-p0 light:text-black/70 dark:text-white/70 font-normal">
                        <span class="font-bold light:text-black dark:text-white">{{ userData.name }}</span>
                        {{ targetLabel }}에게
                    </p>
                    <p class="text-p0 light:text-black/70 dark:text-white/70 font-normal">
                        {{ granted ? "1회 한정 포인트를 이미 받았어요" : "1회 한정 포인트를 얼마나 지급할까요?" }}
                    </p>
                </div>

                <div class="flex flex-col items-center mt-16" aria-live="polite">
                    <template v-if="loading">
                        <USkeleton class="size-25 rounded-full light:bg-elevated dark:bg-accented/50" />
                        <USkeleton class="mt-3 h-6 w-40 rounded-full light:bg-elevated dark:bg-accented/50" />
                    </template>
                    <template v-else-if="error">
                        <UIcon name="i-ph-wifi-slash-thin" class="text-h1 opacity-50" aria-hidden="true" />
                        <p class="text-p0 mt-2 opacity-50">지급 여부를 확인하지 못했어요.</p>
                        <UButton color="neutral" variant="subtle" size="lg" class="mt-3" @click="refresh()">다시 시도</UButton>
                    </template>
                    <template v-else-if="granted">
                        <span class="flex size-25 items-center justify-center rounded-full bg-primary/10 text-primary" aria-hidden="true">
                            <UIcon name="i-ph-check-circle-fill" class="size-16" />
                        </span>
                        <p class="text-p0 mt-3 font-bold">이미 지급되었어요</p>
                        <p class="text-h5 mt-1 font-bold">{{ status?.amount?.toLocaleString() }}<span class="text-p1">P</span></p>
                        <p v-if="status?.granted_at" class="text-ui-p2 mt-1 light:text-black/50 dark:text-white/50">
                            {{ eventTimeLabel(status.granted_at) }} 지급
                        </p>
                        <p
                            v-if="status?.memo"
                            class="mt-3 flex max-w-full items-start gap-1 rounded-xl px-3 py-2 text-ui-p2 light:bg-black/5 dark:bg-white/10"
                        >
                            <UIcon name="i-ph-note-pencil" class="mt-0.5 shrink-0" aria-hidden="true" />
                            <span class="break-all">{{ status.memo }}</span>
                        </p>
                    </template>
                    <template v-else>
                        <!-- 금액 선택 (고정 금액 두 가지) -->
                        <div class="grid w-full grid-cols-2 gap-3">
                            <UButton
                                v-for="value in POINT_ONCE_AMOUNTS"
                                :key="value"
                                :color="amount === value ? 'primary' : 'neutral'"
                                :variant="amount === value ? 'solid' : 'subtle'"
                                class="rounded-2xl flex flex-col items-center justify-center py-6 transition-all active:scale-95"
                                :disabled="isConfirm || isGranting"
                                :aria-pressed="amount === value"
                                @click="amount = value"
                            >
                                <span class="text-h5 font-bold">{{ value.toLocaleString() }}<span class="text-p1">P</span></span>
                            </UButton>
                        </div>
                        <p class="text-ui-p2 mt-3 light:text-black/50 dark:text-white/50">
                            {{ amount === null ? "지급할 포인트를 골라 주세요." : `${amount.toLocaleString()} 포인트를 지급해요.` }}
                        </p>
                    </template>
                </div>
            </div>

            <!-- 메모 입력 (아직 지급하지 않은 경우에만) -->
            <UInput
                v-if="!loading && !error && !granted"
                v-model="memo"
                type="text"
                placeholder="메모 (선택)"
                :maxlength="POINT_ONCE_MEMO_MAX_LENGTH"
                icon="i-ph-note-pencil"
                size="xl"
                class="mb-3 w-full"
                :ui="{ base: 'rounded-xl' }"
                :disabled="isGranting"
            />
            <p class="text-ui-p2 mb-5 flex items-center justify-center light:text-black/50 dark:text-white/50">
                <UIcon name="i-ph-warning" class="mr-1" aria-hidden="true" />
                한 유저에게 한 번만 지급할 수 있고, 지급 후 회수할 수 없어요.
            </p>
            <div class="space-y-3 mb-3">
                <template v-if="!granted">
                    <UButton
                        v-if="!isConfirm"
                        class="rounded-2xl justify-center flex py-4.5 transition-opacity w-full"
                        :disabled="loading || !!error || amount === null"
                        @click="isConfirm = true"
                    >
                        <p class="text-p0">다음</p>
                    </UButton>
                    <UButton
                        v-else
                        class="rounded-2xl justify-center flex py-4.5 transition-opacity w-full"
                        :disabled="isGranting"
                        :loading="isGranting"
                        @click="grant"
                    >
                        <p class="text-p0">{{ !isGranting ? `${amount?.toLocaleString()}P 지급하기` : "처리중.." }}</p>
                    </UButton>
                </template>
                <UButton
                    :color="granted ? 'primary' : 'error'"
                    :variant="granted ? 'solid' : 'soft'"
                    class="rounded-2xl justify-center flex py-4.5 transition-opacity w-full"
                    :disabled="isGranting"
                    @click="granted ? goBack() : isConfirm ? (isConfirm = false) : goBack()"
                >
                    <p class="text-p0">{{ granted ? "다음 유저 확인하기" : isConfirm ? "취소" : "돌아가기" }}</p>
                </UButton>
            </div>
        </div>
    </div>
</template>
