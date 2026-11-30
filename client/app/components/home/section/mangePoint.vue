<script setup lang="ts">
import PageButton from "~/components/setting/object.vue";
</script>

<template>
    <NuxtLink to="/system/userSelect?a=grant-point-manage" v-slot="{ navigate }" custom>
        <PageButton @click="navigate()" icon="i-ph-hand-coins" label="포인트 지급 (관리자)" />
    </NuxtLink>
</template>