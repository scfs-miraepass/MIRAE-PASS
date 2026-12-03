<script setup lang="ts">
import PageButton from "~/components/setting/object.vue";

const selectedEvent = useSelectedEvent();
</script>

<template>
    <NuxtLink
        :to="selectedEvent ? '/system/userSelect?a=event-guestbook' : '/service/event_setup'"
        v-slot="{ navigate }"
        custom
    >
        <PageButton @click="navigate()" icon="i-ph-notebook" label="이벤트 방명록" :value="selectedEvent?.name" />
    </NuxtLink>
</template>
