<script setup lang="ts">
import PageButton from "~/components/setting/object.vue";

// 항상 이벤트 목록으로 간다. 운영 중인 이벤트가 있어도 목록에서 다시 탭해야 하지만, 명단 보기 · 초기화 · 삭제에 늘 닿을 수 있다.
const selectedEvent = useSelectedEvent();
</script>

<template>
    <NuxtLink to="/service/event_setup" v-slot="{ navigate }" custom>
        <PageButton @click="navigate()" icon="i-ph-notebook" label="이벤트 방명록" :value="selectedEvent?.name" />
    </NuxtLink>
</template>
