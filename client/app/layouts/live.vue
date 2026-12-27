<script setup lang="ts">
// 포인트 경매 중계(전광판) 전용 레이아웃. 프로젝터·데스크탑 화면에 꽉 차게 보여주기 위해
// 기본 레이아웃의 여백 없이 전체 화면을 쓰고, 조명이 있는 공간에서도 잘 보이도록 항상 어두운 배경을 사용한다.
</script>

<template>
    <div class="dark w-screen h-screen bg-neutral-950 text-white flex flex-col overflow-hidden">
        <slot />
    </div>
</template>
