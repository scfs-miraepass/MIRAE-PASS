<script setup lang="ts">
import type { NuxtError } from "#app";

const props = defineProps<{
    error: NuxtError;
}>();

const router = useRouter();
const retrying = ref(false);

const status = computed(() => props.error?.status ?? 500);
// 권한이 없거나 없는 페이지는 다시 시도해도 같으므로 홈으로 안내한다.
const canRetry = computed(() => status.value !== 403 && status.value !== 404);

const content = computed(() => {
    switch (status.value) {
        case 403:
            return {
                icon: "i-ph-lock-simple-thin",
                title: "접근 권한이 없어요",
                description: "이 화면은 권한이 있는 계정만 볼 수 있어요.",
            };
        case 404:
            return {
                icon: "i-ph-file-x-thin",
                title: "페이지를 찾을 수 없어요",
                description: "삭제되었거나 잘못된 주소예요.",
            };
        case 502:
        case 503:
        case 504:
            return {
                icon: "i-ph-wifi-slash-thin",
                title: "서버에 연결하지 못했어요",
                description: "인터넷 연결을 확인하거나 잠시 후 다시 시도해주세요.",
            };
        default:
            return {
                icon: "i-ph-smiley-sad-thin",
                title: "문제가 발생했어요",
                description: "잠시 후 다시 시도해주세요.",
            };
    }
});

const retry = async () => {
    retrying.value = true;
    try {
        // 지금 주소로 다시 이동해 세션 확인 등 미들웨어를 다시 실행한다. (같은 주소여도 실행되도록 force)
        // 다시 실패하면 미들웨어가 새 오류를 띄우므로 이 화면이 그대로 남는다.
        const { pathname, search, hash } = window.location;
        await router.replace({ ...router.resolve(pathname + search + hash), force: true });
        await clearError();
    } catch {
        // 오류 화면을 그대로 둔다.
    } finally {
        retrying.value = false;
    }
};

const goHome = () => clearError({ redirect: "/" });
</script>

<template>
    <UApp>
        <main
            role="alert"
            class="w-dvw h-dvh flex flex-col items-center justify-center gap-3 p-7 text-center break-keep"
        >
            <UIcon :name="content.icon" class="text-h2 opacity-50" aria-hidden="true" />
            <h1 class="text-p0 font-semibold">{{ content.title }}</h1>
            <p class="text-p2 leading-[1.4em] light:text-black/50 dark:text-white/50">
                {{ content.description }}
            </p>
            <div class="mt-4 w-full max-w-xs">
                <UButton
                    v-if="canRetry"
                    block
                    size="xl"
                    class="rounded-2xl py-3"
                    :loading="retrying"
                    @click="retry"
                >
                    다시 시도
                </UButton>
                <UButton
                    v-else
                    block
                    size="xl"
                    color="neutral"
                    variant="subtle"
                    class="rounded-2xl py-3"
                    @click="goHome"
                >
                    홈으로 가기
                </UButton>
            </div>
        </main>
    </UApp>
</template>
