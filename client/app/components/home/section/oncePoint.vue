<script setup lang="ts">
import PageButton from "~/components/setting/object.vue";
</script>

<template>
    <NuxtLink to="/system/userSelect?a=grant-point-once" v-slot="{ navigate }" custom>
        <PageButton @click="navigate()" icon="i-ph-gift" label="포인트 1회 지급" />
    </NuxtLink>
</template>
