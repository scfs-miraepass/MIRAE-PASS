<script setup lang="ts">
import { Motion } from "motion-v";
import type { User, GetLimitResponse } from '@miraepass/api-client'
import type { InputEmit } from '@/components/numberPad/index.vue'

definePageMeta({
    middleware: [
        (to, from) => {
            const action = to.query.a as string | undefined
            if (action != 'grant' && action != 'deduct' && action != 'manage') {
                return navigateTo("/", { replace: true });
            }
            const userData = useState<User | undefined>(
                "system.user-select.uesr",
            );
            if (!userData.value) {
                return navigateTo("/", { replace: true });
            }
        },
    ],
    permissions: { or: [ UserPermission._GRANT_POINT, UserPermission._DEDUCT_POINT, UserPermission._MANAGE_POINT ] } as PermissionCondition
});

const route = useRoute();
const session = useSession();
const userData = useState<User>("system.user-select.uesr");
const amount = ref<number>(0);
const isConfirm = ref<boolean>(false);
const isLoading = ref<boolean>(false);
const isComplete = ref<boolean>(false);
const memoValue = ref<string>('');
const isDeduct = computed<boolean>(() => route.query.a == "deduct");
const isManage = computed<boolean>(() => route.query.a == "manage");
const pointLimit = ref<GetLimitResponse>({
    limit: 0,
    target_limit: 0,
});

const pointError = ref<boolean>(false);
const [pointScope, pointAnimate] = useAnimate();

if (import.meta.client) {
    if (!isDeduct.value && !isManage.value) {
        const req = await $API.getLimitPointLimitTargetUserIdGet({
            path: {
                target_user_id: userData.value.id!,
            },
        });
        if (req.error) {
            // TODO: 에러 처리
        } else {
            pointLimit.value = req.data.data;
        }
    }
}

const onButton = async () => {
    isLoading.value = true;

    let req;
    const history_type = session.value!.history_type || (session.value?.type == "teacher"? "teacher":"etc")
    const body = {
        target_user_id: userData.value.id!,
        amount: amount.value,
        change_type: history_type,
        memo: memoValue.value.trim().length > 0 ? memoValue.value.trim() : undefined
    }
    if (isDeduct.value) {
        req = await $API.deductPointsPointDeductPost({ body: body });
    } else {
        req = await $API.grantPointsPointGrantPost({ body: body, query: { manage: isManage.value } });
    }
    if (req.error) {
        // TODO: 에러처리
        return;
    }
    isComplete.value = true;
};

const onInput = ({ value: val, vibration }: InputEmit) => {
    const currentStr = String(amount.value);
    if (currentStr.length >= 6) return; // 최대 6자리 제한

    // 초기값이 0이면 새 숫자로 교체, 아니면 뒤에 추가
    const _new = Number(amount.value === 0 ? val : currentStr + val);
    if (!isManage.value) {
        const limit = isDeduct.value
            ? userData.value.point!
            : Math.min(pointLimit.value!.target_limit, pointLimit.value!.limit)!;
        if (_new > limit) {
            vibration(20);
            setTimeout(() => vibration(100), 100);

            pointError.value = true;
            pointAnimate(
                pointScope.value,
                { translate: "20px" },
                { type: "spring", stiffness: 700, damping: 3, mass: 0.5 },
            );
            setTimeout(
                () =>
                    pointAnimate(
                        pointScope.value,
                        { translate: "0" },
                        { type: "spring", stiffness: 700, damping: 3, mass: 0.5 },
                    ),
                25,
            );
            return;
        }
    }
    pointError.value = false;
    amount.value = _new;
};

const onDelete = () => {
    const currentStr = String(amount.value);
    if (currentStr.length <= 1) {
        amount.value = 0;
    } else {
        amount.value = Number(currentStr.slice(0, -1));
    }
    pointError.value = false;
};
</script>

<template>
    <div class="flex-1 overflow-hidden flex flex-col relative">
        <div class="flex items-center mb-4 z-10">
            <UButton
                :disabled="isConfirm"
                @click="$router.back()"
                color="neutral"
                variant="ghost"
                icon="i-ph-caret-left-bold"
                class="p-2 rounded-2xl hover:bg-accented active:bg-accented focus-visible:bg-accented"
                size="xl"
            />
        </div>
        <div
            class="flex-1 flex flex-col transition"
            :class="{
                'pointer-events-none opacity-0 -translate-x-4': isComplete,
            }"
        >
            <div class="flex-1 flex flex-col">
                <!-- 상단 타이틀 -->
                <div class="mt-10" v-if="isDeduct">
                    <p
                        class="text-p0 light:text-black/70 dark:text-white/70 font-normal"
                    >
                        <span
                            class="font-bold light:text-black dark:text-white"
                            >{{ userData.name }}</span
                        >
                        {{ userData.type == "student" ? "학생" : "선생님" }}의
                        포인트에서
                    </p>
                    <p
                        class="text-p0 text-black/70 dark:text-white/70 font-normal"
                    >
                        얼마나 결제할까요?
                    </p>
                </div>
                <div class="mt-10" v-else>
                    <p
                        class="text-p0 light:text-black/70 dark:text-white/70 font-normal"
                    >
                        <span
                            class="font-bold light:text-black dark:text-white"
                            >{{ userData.name }}</span
                        >
                        {{ userData.type == "student" ? "학생" : "선생님" }}에게 포인트를
                    </p>
                    <p
                        class="text-p0 text-black/70 dark:text-white/70 font-normal"
                    >
                        얼마나 지급할까요?
                    </p>
                </div>

                <!-- 지급/차감할 포인트 UI -->
                <div
                    class="flex flex-col items-center justify-center flex-1 mb-11.5"
                >
                    <div class="flex items-center">
                        <span class="text-h2 font-bold">{{
                            amount.toLocaleString()
                        }}</span>
                        <span class="text-h4">P</span>
                    </div>
                    <p
                        class="text-ui-p2 mt-2 px-3 py-1.5 rounded-xl dark:bg-muted light:text-black/45 dark:text-white/40"
                        :class="{ 'text-error!': pointError }"
                        ref="pointScope"
                        v-if="!isManage"
                    >
                        <template v-if="isDeduct">
                            {{ userData.point!.toLocaleString() }} 포인트
                            사용가능
                        </template>
                        <template v-else>
                            {{
                                Math.min(
                                    pointLimit.target_limit,
                                    pointLimit.limit,
                                ).toLocaleString()
                            }}
                            포인트 지급가능
                        </template>
                    </p>

                    <!-- 메모 (확인 단계에서만 표시) -->
                    <Motion
                        class="w-full px-5"
                        :initial="{ marginTop: '-1.625rem', opacity: 0 }"
                        :animate="{
                            marginTop: !isConfirm ? '-1.625rem' : '1.5rem',
                            opacity: !isConfirm ? 0 : 1,
                        }"
                        :transition="{
                            duration: 0.8,
                            ease: [0, 0.71, 0.2, 1.01],
                        }"
                    >
                        <UInput
                            v-model="memoValue"
                            type="text"
                            placeholder="메모 (선택)"
                            maxlength="100"
                            icon="i-ph-note-pencil"
                            size="xl"
                            class="w-full"
                            :ui="{ base: 'rounded-xl' }"
                            :disabled="!isConfirm || isLoading"
                        />
                    </Motion>
                </div>
            </div>

            <!-- 하단 경고 -->
            <p
                class="text-ui-p2 mb-5 flex items-center justify-center light:text-black/50 dark:text-white/50 transition-opacity"
                :class="[isConfirm ? 'opacity-100' : 'opacity-0']"
            >
                <UIcon name="i-ph-warning" class="mr-1" />
                {{
                    isDeduct
                        ? `${session?.type == 'service'? '결제가':'차감이'} 진행된 이후에는 취소할 수 없어요.`
                        : "지급된 이후에는 회수할 수 없어요."
                }}
            </p>

            <!-- 버튼(다음, 취소, 진행) UI -->
            <div class="flex gap-3 mb-3">
                <UButton
                    class="rounded-2xl justify-center flex py-4.5 transition-opacity w-full"
                    :disabled="amount <= 0 || pointError"
                    @click="
                        () => {
                            isConfirm = true;
                        }
                    "
                    v-if="!isConfirm"
                >
                    <p class="text-p0">다음</p>
                </UButton>
                <UButton
                    class="rounded-2xl justify-center flex py-4.5 transition-opacity w-full"
                    :disabled="isLoading"
                    :loading="isLoading"
                    @click="onButton"
                    v-else
                >
                    <p class="text-p0">
                        {{
                            !isLoading
                                ? isDeduct
                                    ? `${session?.type == 'service'? '결제':'차감'}하기`
                                    : "지급하기"
                                : "처리중.."
                        }}
                    </p>
                </UButton>
                <Motion
                    class="aspect-square shrink-0 flex w-15"
                    :initial="{ marginRight: '-100%' }"
                    :animate="{
                        marginRight: !isConfirm || isLoading ? '-100%' : 0,
                    }"
                    :transition="{
                        type: 'spring',
                        duration: !isConfirm || isLoading ? 2.4 : 0.8,
                        bounce: 0.15,
                    }"
                >
                    <UButton
                        color="error"
                        variant="soft"
                        class="rounded-2xl justify-center flex py-4.5 transition-opacity text-nowrap w-full h-full"
                        :disabled="isLoading"
                        @click="
                            () => {
                                isConfirm = false;
                            }
                        "
                    >
                        <p class="text-p0">취소</p>
                    </UButton>
                </Motion>
            </div>

            <!-- 키패드 UI -->
            <NumberPad @input="onInput" @delete="onDelete" :hidden="isConfirm" />
        </div>
        <div
            class="pt-10 h-full w-full flex flex-col items-center justify-center absolute transition"
            :class="{
                'pointer-events-none opacity-0 translate-x-4': !isComplete,
            }"
        >
            <div
                class="h-full flex flex-col justify-center items-center text-ui-p1 opacity-50"
            >
                <UIcon name="i-ph-check-circle" class="text-h2 mb-1.5" />
                {{
                    isDeduct
                        ? `${session?.type == 'service'? '결제가':'차감이'} 정상적으로 되었어요.`
                        : "정상적으로 지급되었어요."
                }}
            </div>
            <NuxtLink
                :to="`/system/userSelect?a=${isManage? 'grant-point-manage' : (isDeduct? 'deduct-point':'grant-point')}`"
                v-slot="{ navigate }"
                custom
            >
                <UButton
                    class="rounded-2xl justify-center flex py-4.5 transition-opacity mb-3 w-full"
                    @click="navigate()"
                >
                    <p class="text-p0">돌아가기</p>
                </UButton>
            </NuxtLink>
        </div>
    </div>
</template>
