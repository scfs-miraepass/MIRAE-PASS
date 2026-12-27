<script setup lang="ts">
import type { UserType, User } from "@miraepass/api-client";
import { permissionsMiddleware } from "@/middleware/permissions.global";

const session = useSession()
const route = useRoute();

const actionList = computed<{
    [key: string]: {
        title: string;
        selectUrl: string;
        searchTarget: UserType[];
        permissions: PermissionCondition;
        // true면 여러 명을 골라 한 번에 넘깁니다. (system.user-select.users 사용)
        multiple?: boolean;
        // 검색 대신 다른 방식으로 대상을 고르는 화면으로 가는 보조 버튼 (예: 학급 단위 스티커 지급)
        secondary?: { label: string; icon: string; to: string };
        // 뒤로가기 버튼이 갈 곳. 없으면 홈 (예: 이벤트 방명록은 이벤트 목록으로)
        backUrl?: string;
    }
}>(() => {
    return {
        "service-stamp": {
            title: "스탬프 지급",
            selectUrl: "/service/stamp",
            searchTarget: ["student", "teacher"],
            permissions: [ UserPermission.GIVE_STAMP ]
        },
        "give-sticker": {
            title: "스티커 지급",
            selectUrl: "/service/sticker",
            searchTarget: ["student", "teacher"],
            permissions: [ UserPermission.GIVE_STICKER ],
            multiple: true,
            // 학급 지급은 서버가 서비스 계정만 허용하므로 서비스 계정에게만 보여줍니다.
            secondary: session.value?.type == "service"
                ? { label: "학급 단위로 주기", icon: "i-ph-chalkboard-teacher", to: "/service/stickerClass" }
                : undefined,
        },
        "grant-point": {
            title: "포인트 지급",
            selectUrl: "/system/pointProcessing?a=grant",
            searchTarget: session.value?.type == "teacher"? ["student"]:["student", "teacher"],
            permissions: [ UserPermission.GRANT_POINT ]
        },
        "deduct-point": {
            title: session.value?.type == "service"? "포인트 결제":"포인트 차감",
            selectUrl: "/system/pointProcessing?a=deduct",
            searchTarget: session.value?.type == "teacher"? ["student"]:["student", "teacher"],
            permissions: [ UserPermission.DEDUCT_POINT ]
        },
        "grant-point-manage": {
            title: "포인트 지급 (관리자)",
            selectUrl: "/system/pointProcessing?a=manage",
            searchTarget: ["student", "teacher"],
            permissions: [ UserPermission.MANAGE_POINT ]
        },
        "grant-point-once": {
            title: "포인트 1회 지급",
            selectUrl: "/system/pointOnce",
            searchTarget: ["student", "teacher"],
            permissions: [ UserPermission.GRANT_ONCE_POINT ]
        },
        "event-guestbook": {
            title: "이벤트 방명록",
            selectUrl: "/service/event",
            searchTarget: ["student"],
            permissions: [ UserPermission.MANAGE_EVENT ],
            backUrl: "/service/event_setup"
        }
    }
})
const action = computed(() => actionList.value[route.query.a as string]!);

const search = ref<string>("");
const searchResult = ref<User[]>([]);
const hiddenResult = ref<boolean>(false);
const loadingResult = ref<boolean>(false);
let searchTimeout: any;
let beforeSearch: string = "";

watch(searchResult, () => {
    loadingResult.value = false;
    hiddenResult.value = false;
});

definePageMeta({
    middleware: [
        (to, from) => {
            if (!to.query.a || !actionList.value[to.query.a as string]) {
                return navigateTo("/", { replace: true });
            }
            return permissionsMiddleware(
                to,
                from,
                actionList.value[to.query.a as string]!.permissions,
            );
        },
    ],
});

const userSearch = async () => {
    const _search = search.value.replaceAll(" ", "");
    if (beforeSearch == _search) return;
    beforeSearch = _search;
    if (_search.length <= 0) {
        searchResult.value = [];
        return;
    }
    setTimeout(() => {
        if (hiddenResult.value) {
            loadingResult.value = true;
        }
    }, 350);
    const req = await $API.searchSearchGet({
        query: {
            q: _search,
            t: action.value.searchTarget,
        },
    });
    if (req.error) {
        // TODO: 에러 처리
        return;
    }
    searchResult.value = req.data.data;
};

const onSearchInput = async (event: InputEvent) => {
    hiddenResult.value = true;
    search.value = (event.target as HTMLInputElement).value;
    if (searchTimeout) clearTimeout(searchTimeout);
    searchTimeout = setTimeout(async () => {
        await userSearch();
    }, 200);
};

// 다중 선택 모드에서 고른 사용자 (검색어를 바꿔도 유지)
const selectedUsers = ref<User[]>([]);
const isSelected = (user: User) => selectedUsers.value.some((u) => u.id === user.id);

const toggleSelect = (user: User) => {
    if (isSelected(user)) {
        selectedUsers.value = selectedUsers.value.filter((u) => u.id !== user.id);
    } else {
        selectedUsers.value = [...selectedUsers.value, user];
    }
};

const onSelect = (user: User) => {
    if (action.value.multiple) {
        toggleSelect(user);
        return;
    }

    const userData = useState<User | undefined>(
        "system.user-select.uesr",
        () => undefined,
    );
    userData.value = user;

    navigateTo(action.value.selectUrl);
};

const onSubmitSelected = () => {
    if (selectedUsers.value.length <= 0) return;

    const users = useState<User[] | undefined>(
        "system.user-select.users",
        () => undefined,
    );
    users.value = selectedUsers.value;

    navigateTo(action.value.selectUrl);
};
</script>

<template>
    <div class="flex items-center mb-4">
        <NuxtLink :to="action.backUrl ?? '/'" v-slot="{ navigate }" custom>
            <UButton
                @click="navigate()"
                color="neutral"
                variant="ghost"
                icon="i-ph-caret-left-bold"
                class="p-2 rounded-2xl hover:bg-accented active:bg-accented focus-visible:bg-accented"
                size="xl"
            />
        </NuxtLink>
        <p class="text-2xl font-bold text-gray-900 dark:text-white ml-1">
            {{ action.title }}
        </p>
    </div>
    <div class="flex-1 flex flex-col">
        <UInput
            type="text"
            size="xl"
            class="w-full"
            icon="i-ph-magnifying-glass"
            placeholder="이름또는 학번"
            :ui="{ base: 'rounded-2xl' }"
            @input="onSearchInput"
            v-model="search"
        />
        <!-- 보조 버튼: 검색 대신 학급 단위로 대상을 고르는 화면으로 이동 -->
        <UButton
            v-if="action.secondary"
            variant="soft"
            color="neutral"
            size="xl"
            :icon="action.secondary.icon"
            trailing-icon="i-ph-caret-right"
            class="w-full mt-3 rounded-2xl justify-between"
            :ui="{ trailingIcon: 'ml-auto' }"
            @click="navigateTo(action.secondary.to)"
        >
            {{ action.secondary.label }}
        </UButton>
        <!-- 다중 선택 모드: 고른 사용자 칩 (탭하면 해제) -->
        <div
            v-if="action.multiple && selectedUsers.length > 0"
            class="flex flex-wrap gap-2 mt-3"
        >
            <UBadge
                v-for="u in selectedUsers"
                :key="u.id!"
                color="neutral"
                variant="subtle"
                class="rounded-full cursor-pointer pl-3 pr-2 py-1 gap-1 transition-all active:scale-95"
                @click="toggleSelect(u)"
            >
                {{ u.name }}
                <UIcon name="i-ph-x" />
            </UBadge>
        </div>
        <hr class="my-3 border-default" />
        <div
            class="px-1 py-2.5 light:bg-default dark:bg-muted rounded-2xl flex-1 overflow-y-scroll relative flex flex-col"
        >
            <div
                class="w-full h-full flex flex-col justify-center items-center transition-opacity duration-250 absolute top-0 left-0 pointer-events-none"
                :class="{ 'opacity-0!': !loadingResult }"
            >
                <USkeleton
                    class="flex flex-col justify-center items-center bg-transparent"
                >
                    <UIcon
                        name="i-ph-spinner-gap"
                        class="text-h2 mb-1.5 animate-spin"
                    />
                    검색중..
                </USkeleton>
            </div>
            <div
                class="flex-1 flex flex-col transition-opacity duration-250"
                :class="{
                    'max-h-0': searchResult.length > 0,
                    'opacity-0': hiddenResult,
                }"
            >
                <p
                    class="px-5 pt-4.5 pb-1.5 text-ui-p2 light:text-black/50 dark:text-white/50"
                >
                    {{ searchResult.length }}명의 사용자를 찾았어요.
                </p>
                <div
                    class="flex-1 flex flex-col items-center justify-center text-ui-p1 opacity-50"
                    v-if="searchResult.length <= 0"
                >
                    <UIcon
                        :name="
                            search.length > 0
                                ? 'i-ph-smiley-sad-thin'
                                : 'i-ph-magnifying-glass-thin'
                        "
                        class="text-h2 mb-1.5"
                    />
                    {{
                        search.length > 0
                            ? "찾지 못했어요."
                            : "지금 찾아보세요!"
                    }}
                </div>

                <button
                    class="px-5 py-4.5 rounded-xl flex flex-col items-start transition-all active:opacity-50 active:bg-accented relative"
                    :class="[{ 'bg-elevated scale-95': action.multiple && isSelected(i) }, action.multiple && isSelected(i) ?'active:scale-92':'active:scale-95']"
                    v-for="i in searchResult"
                    :key="i.id!"
                    @click="onSelect(i)"
                >
                    <UIcon
                        v-if="action.multiple && isSelected(i)"
                        name="i-ph-check-circle-fill"
                        class="absolute right-5 top-1/2 -translate-y-1/2 text-primary text-h6"
                    />
                    <div class="flex items-center text-ui-p2">
                        <p
                            class="rounded-full bg-green-400 px-3 py-1.5 mr-2"
                            v-if="!i.number"
                        >
                            교사
                        </p>
                        <p
                            class="rounded-full bg-rose-400 px-3 py-1.5 mr-2"
                            v-else-if="i.number <= 2"
                        >
                            바이오메디컬과
                        </p>
                        <p
                            class="rounded-full bg-blue-400 px-3 py-1.5 mr-2"
                            v-else-if="i.number <= 4"
                        >
                            소프트웨어통신과
                        </p>
                        <p
                            class="rounded-full bg-yellow-400 px-3 py-1.5 mr-2"
                            v-else
                        >
                            IoT전기전자과
                        </p>
                        <template v-if="i.number"
                            >{{ i.grade }}학년 {{ i.number }}반</template
                        >
                    </div>
                    <p class="text-p0 mt-1.5">{{ i.name }}</p>
                </button>
            </div>
        </div>
        <!-- 다중 선택 모드: 고른 사용자들을 다음 화면으로 넘기는 버튼 -->
        <UButton
            v-if="action.multiple && selectedUsers.length > 0"
            class="rounded-2xl justify-center flex py-4.5 transition-opacity w-full mt-3 mb-3"
            @click="onSubmitSelected"
        >
            <p class="text-p0">{{ selectedUsers.length }}명에게 스티커 주기</p>
        </UButton>
    </div>
</template>
