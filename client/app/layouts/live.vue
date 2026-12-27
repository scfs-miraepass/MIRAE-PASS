<script setup lang="ts">
// 포인트 경매 중계(전광판) 전용 레이아웃. 기본 레이아웃과 같은 배경·여백을 쓰되 세션 확인 없이 전체 화면을 채운다.
</script>

<template>
    <div class="w-screen h-screen p-5 flex flex-col overflow-hidden">
        <slot />
    </div>
</template>
