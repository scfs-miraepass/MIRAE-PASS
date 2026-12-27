<script setup lang="ts">
// 포인트 경매 중계(전광판) 전용 레이아웃. 프로젝터·데스크탑 화면에 꽉 차게 보여주기 위해
// 기본 레이아웃의 여백 없이 전체 화면을 쓰고, 배경·색은 앱의 다른 화면과 같은 토큰(라이트·다크 모드 연동)을 따른다.
</script>

<template>
    <div class="w-screen h-screen flex flex-col overflow-hidden">
        <slot />
    </div>
</template>
