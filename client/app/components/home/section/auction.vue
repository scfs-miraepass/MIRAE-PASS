<script setup lang="ts">
import PageButton from "~/components/setting/object.vue";
</script>

<template>
    <NuxtLink to="/auction" v-slot="{ navigate }" custom>
        <PageButton @click="navigate()" icon="i-ph-gavel" label="포인트 경매" />
    </NuxtLink>
</template>
