<script setup lang="ts">
// 포인트 경매 중계(전광판) 전용 레이아웃. 시안에 맞춰 항상 어두운 배경을 쓰고, 여백 없이 전체 화면을 채운다.
</script>

<template>
    <div class="dark w-screen h-screen bg-[#0b1220] text-white flex flex-col overflow-hidden">
        <slot />
    </div>
</template>
