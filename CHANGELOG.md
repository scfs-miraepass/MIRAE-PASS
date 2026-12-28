# [1.24.0](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.23.0...v1.24.0) (2026-12-28)


### Features

* 포인트 경매 중계 화면을 로그인 없이 열 수 있도록 변경 ([#85](https://github.com/scfs-miraepass/MIRAE-PASS/issues/85)) ([0841611](https://github.com/scfs-miraepass/MIRAE-PASS/commit/0841611ef26829082b68be9e6ae66acaccc50974))
* 포인트 경매에 최대 변동 가격(한 번에 올릴 수 있는 상한)과 현재 1위 재입찰 제한 추가 ([#86](https://github.com/scfs-miraepass/MIRAE-PASS/issues/86)) ([bc453b8](https://github.com/scfs-miraepass/MIRAE-PASS/commit/bc453b89cdd2e206f76fd6915dbb9985fcc54196))

# [1.24.0-dev.2](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.24.0-dev.1...v1.24.0-dev.2) (2026-12-28)


### Features

* 포인트 경매 중계 화면을 로그인 없이 열 수 있도록 변경 ([#85](https://github.com/scfs-miraepass/MIRAE-PASS/issues/85)) ([0841611](https://github.com/scfs-miraepass/MIRAE-PASS/commit/0841611ef26829082b68be9e6ae66acaccc50974))

# [1.24.0-dev.1](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.23.0...v1.24.0-dev.1) (2026-12-28)


### Features

* 포인트 경매에 최대 변동 가격(한 번에 올릴 수 있는 상한)과 현재 1위 재입찰 제한 추가 ([#86](https://github.com/scfs-miraepass/MIRAE-PASS/issues/86)) ([bc453b8](https://github.com/scfs-miraepass/MIRAE-PASS/commit/bc453b89cdd2e206f76fd6915dbb9985fcc54196))

# [1.23.0](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.22.0...v1.23.0) (2026-12-27)


### Bug Fixes

* **client:** 일시적 서버 오류(5xx·네트워크)에도 로그아웃되던 문제 해결 ([#82](https://github.com/scfs-miraepass/MIRAE-PASS/issues/82)) ([1023692](https://github.com/scfs-miraepass/MIRAE-PASS/commit/10236921df60d254a424a9ed793ea16b6a3e6f1b)), closes [#76](https://github.com/scfs-miraepass/MIRAE-PASS/issues/76)
* 권한 비트를 32비트 넘게 쓸 수 있도록 저장 타입(BIGINT)과 프런트 판정(BigInt) 변경 ([#80](https://github.com/scfs-miraepass/MIRAE-PASS/issues/80)) ([8713ced](https://github.com/scfs-miraepass/MIRAE-PASS/commit/8713ced9984436cc3981014ae4a7c3b2815eec6b)), closes [#79](https://github.com/scfs-miraepass/MIRAE-PASS/issues/79)


### Features

* 앱 알림 추가 ([#47](https://github.com/scfs-miraepass/MIRAE-PASS/issues/47)) ([9ab277c](https://github.com/scfs-miraepass/MIRAE-PASS/commit/9ab277caa124232f877e92ed63d3accee84ce0c7)), closes [#74](https://github.com/scfs-miraepass/MIRAE-PASS/issues/74) [#75](https://github.com/scfs-miraepass/MIRAE-PASS/issues/75)
* 유저당 1회 한정 포인트 지급 기능 추가 (3,000 · 5,000 고정, GRANT_ONCE_POINT 권한) ([#81](https://github.com/scfs-miraepass/MIRAE-PASS/issues/81)) ([1fb3669](https://github.com/scfs-miraepass/MIRAE-PASS/commit/1fb36693eb00f8a04d2ebe2a38ca74c834fdd483))
* 포인트 경매(물품 입찰·실시간 순위·데스크탑 중계) 기능 추가 ([#78](https://github.com/scfs-miraepass/MIRAE-PASS/issues/78)) ([531af48](https://github.com/scfs-miraepass/MIRAE-PASS/commit/531af485df8400665a4fcc3889a45708441be4ac)), closes [#80](https://github.com/scfs-miraepass/MIRAE-PASS/issues/80) [#79](https://github.com/scfs-miraepass/MIRAE-PASS/issues/79)

# [1.23.0-dev.3](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.23.0-dev.2...v1.23.0-dev.3) (2026-12-27)


### Bug Fixes

* **client:** 일시적 서버 오류(5xx·네트워크)에도 로그아웃되던 문제 해결 ([#82](https://github.com/scfs-miraepass/MIRAE-PASS/issues/82)) ([1023692](https://github.com/scfs-miraepass/MIRAE-PASS/commit/10236921df60d254a424a9ed793ea16b6a3e6f1b)), closes [#76](https://github.com/scfs-miraepass/MIRAE-PASS/issues/76)

# [1.23.0-dev.2](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.23.0-dev.1...v1.23.0-dev.2) (2026-12-27)


### Features

* 유저당 1회 한정 포인트 지급 기능 추가 (3,000 · 5,000 고정, GRANT_ONCE_POINT 권한) ([#81](https://github.com/scfs-miraepass/MIRAE-PASS/issues/81)) ([1fb3669](https://github.com/scfs-miraepass/MIRAE-PASS/commit/1fb36693eb00f8a04d2ebe2a38ca74c834fdd483))
* 포인트 경매(물품 입찰·실시간 순위·데스크탑 중계) 기능 추가 ([#78](https://github.com/scfs-miraepass/MIRAE-PASS/issues/78)) ([531af48](https://github.com/scfs-miraepass/MIRAE-PASS/commit/531af485df8400665a4fcc3889a45708441be4ac)), closes [#80](https://github.com/scfs-miraepass/MIRAE-PASS/issues/80) [#79](https://github.com/scfs-miraepass/MIRAE-PASS/issues/79)

# [1.23.0-dev.1](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.22.0...v1.23.0-dev.1) (2026-12-27)


### Bug Fixes

* 권한 비트를 32비트 넘게 쓸 수 있도록 저장 타입(BIGINT)과 프런트 판정(BigInt) 변경 ([#80](https://github.com/scfs-miraepass/MIRAE-PASS/issues/80)) ([8713ced](https://github.com/scfs-miraepass/MIRAE-PASS/commit/8713ced9984436cc3981014ae4a7c3b2815eec6b)), closes [#79](https://github.com/scfs-miraepass/MIRAE-PASS/issues/79)


### Features

* 앱 알림 추가 ([#47](https://github.com/scfs-miraepass/MIRAE-PASS/issues/47)) ([9ab277c](https://github.com/scfs-miraepass/MIRAE-PASS/commit/9ab277caa124232f877e92ed63d3accee84ce0c7)), closes [#74](https://github.com/scfs-miraepass/MIRAE-PASS/issues/74) [#75](https://github.com/scfs-miraepass/MIRAE-PASS/issues/75)

# [1.22.0](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.21.0...v1.22.0) (2026-12-14)


### Bug Fixes

* **server:** 로그인 세션 TTL이 적용되지 않는 문제 해결 및 기본 유지 기간 30일로 변경 ([#74](https://github.com/scfs-miraepass/MIRAE-PASS/issues/74)) ([bb4dfcb](https://github.com/scfs-miraepass/MIRAE-PASS/commit/bb4dfcb9647942dafb6bddd6c3e38810ab9c8ea5))


### Features

* 이벤트 방명록 참여 기록에 메모 추가 ([#75](https://github.com/scfs-miraepass/MIRAE-PASS/issues/75)) ([caa7746](https://github.com/scfs-miraepass/MIRAE-PASS/commit/caa77460112b753f125fa4ff1c922f1336b0339c))

# [1.22.0-dev.1](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.21.1-dev.1...v1.22.0-dev.1) (2026-12-14)


### Features

* 이벤트 방명록 참여 기록에 메모 추가 ([#75](https://github.com/scfs-miraepass/MIRAE-PASS/issues/75)) ([caa7746](https://github.com/scfs-miraepass/MIRAE-PASS/commit/caa77460112b753f125fa4ff1c922f1336b0339c))

## [1.21.1-dev.1](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.21.0...v1.21.1-dev.1) (2026-12-14)


### Bug Fixes

* **server:** 로그인 세션 TTL이 적용되지 않는 문제 해결 및 기본 유지 기간 30일로 변경 ([#74](https://github.com/scfs-miraepass/MIRAE-PASS/issues/74)) ([bb4dfcb](https://github.com/scfs-miraepass/MIRAE-PASS/commit/bb4dfcb9647942dafb6bddd6c3e38810ab9c8ea5))

# [1.21.0](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.20.0...v1.21.0) (2026-12-14)


### Features

* 이벤트 방명록(학생 1회 참여 확인·기록) 기능 추가 ([#63](https://github.com/scfs-miraepass/MIRAE-PASS/issues/63)) ([9ff8aea](https://github.com/scfs-miraepass/MIRAE-PASS/commit/9ff8aeaf83468115f95c8d813cea6de77758372b))
* 학급 스티커 지급 요청당 개수 제한 해제 ([#66](https://github.com/scfs-miraepass/MIRAE-PASS/issues/66)) ([1ca6e82](https://github.com/scfs-miraepass/MIRAE-PASS/commit/1ca6e8204dda4effdf1a38579c6aba5e336c3d59))

# [1.21.0-dev.2](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.21.0-dev.1...v1.21.0-dev.2) (2026-12-14)


### Features

* 이벤트 방명록(학생 1회 참여 확인·기록) 기능 추가 ([#63](https://github.com/scfs-miraepass/MIRAE-PASS/issues/63)) ([9ff8aea](https://github.com/scfs-miraepass/MIRAE-PASS/commit/9ff8aeaf83468115f95c8d813cea6de77758372b))

# [1.21.0-dev.1](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.20.0...v1.21.0-dev.1) (2026-12-10)


### Features

* 학급 스티커 지급 요청당 개수 제한 해제 ([#66](https://github.com/scfs-miraepass/MIRAE-PASS/issues/66)) ([1ca6e82](https://github.com/scfs-miraepass/MIRAE-PASS/commit/1ca6e8204dda4effdf1a38579c6aba5e336c3d59))

# [1.20.0](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.19.0...v1.20.0) (2026-12-09)


### Bug Fixes

* **client:** 서비스 워커를 직접 구현하여 기존 Build 파일을 이용하는 현상 수정 ([#46](https://github.com/scfs-miraepass/MIRAE-PASS/issues/46)) ([268c19a](https://github.com/scfs-miraepass/MIRAE-PASS/commit/268c19ae201d36dafd5541980aa700bfec637aed))
* **server:** DB · 응답 · 로그 시간대를 KST로 통일 ([#13](https://github.com/scfs-miraepass/MIRAE-PASS/issues/13)) ([#56](https://github.com/scfs-miraepass/MIRAE-PASS/issues/56)) ([5ade4f7](https://github.com/scfs-miraepass/MIRAE-PASS/commit/5ade4f744b01632c27560283d2a597ad39ec2acf))
* **server:** is_admin 제거 이후 동작하지 않는 CLI 명령어 수정 ([#69](https://github.com/scfs-miraepass/MIRAE-PASS/issues/69)) ([c9db8c5](https://github.com/scfs-miraepass/MIRAE-PASS/commit/c9db8c56c7fad46bc70691ba528481bffe18125f)), closes [#65](https://github.com/scfs-miraepass/MIRAE-PASS/issues/65)
* **server:** 교사 랭킹이 정상적으로 불러와지지 않는 문제 해결 ([439365c](https://github.com/scfs-miraepass/MIRAE-PASS/commit/439365c877d568033d6fe5d3e47736efd0ab8270))
* **server:** 노래방 파티원이 2명 이상일 때 내 파티 조회 · 입찰 500 오류 해결 ([#68](https://github.com/scfs-miraepass/MIRAE-PASS/issues/68)) ([c671fe5](https://github.com/scfs-miraepass/MIRAE-PASS/commit/c671fe5862a2572bc23ffae6527daa12be645ee7)), closes [#59](https://github.com/scfs-miraepass/MIRAE-PASS/issues/59)
* **server:** 로그 파일 구조 정리와 보관 기간 · 압축 적용 ([#61](https://github.com/scfs-miraepass/MIRAE-PASS/issues/61)) ([9639e89](https://github.com/scfs-miraepass/MIRAE-PASS/commit/9639e897f352580f4cc5b92e8815c953e127a7cd)), closes [#13](https://github.com/scfs-miraepass/MIRAE-PASS/issues/13) [#13](https://github.com/scfs-miraepass/MIRAE-PASS/issues/13) [#13](https://github.com/scfs-miraepass/MIRAE-PASS/issues/13)
* **server:** 모든 날짜 컬럼을 KST 시간대가 붙은 값으로 저장·조회 ([#57](https://github.com/scfs-miraepass/MIRAE-PASS/issues/57)) ([234a395](https://github.com/scfs-miraepass/MIRAE-PASS/commit/234a3951a1c7fda54b948ec19a4e6e28981a53fe)), closes [#13](https://github.com/scfs-miraepass/MIRAE-PASS/issues/13)


### Features

* **server:** 상태 확인 엔드포인트(/health) 및 Docker healthcheck 추가 ([#70](https://github.com/scfs-miraepass/MIRAE-PASS/issues/70)) ([2393c5b](https://github.com/scfs-miraepass/MIRAE-PASS/commit/2393c5b39df6ed91426a392bae8615c014fd0e56)), closes [#60](https://github.com/scfs-miraepass/MIRAE-PASS/issues/60)
* 사용하지 않는 퀘스트 기능 제거 ([#58](https://github.com/scfs-miraepass/MIRAE-PASS/issues/58)) ([0deaab6](https://github.com/scfs-miraepass/MIRAE-PASS/commit/0deaab6931b725e225c035cd90515564db51c467)), closes [#13](https://github.com/scfs-miraepass/MIRAE-PASS/issues/13)

# [1.20.0-dev.5](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.20.0-dev.4...v1.20.0-dev.5) (2026-12-09)


### Bug Fixes

* **server:** is_admin 제거 이후 동작하지 않는 CLI 명령어 수정 ([#69](https://github.com/scfs-miraepass/MIRAE-PASS/issues/69)) ([c9db8c5](https://github.com/scfs-miraepass/MIRAE-PASS/commit/c9db8c56c7fad46bc70691ba528481bffe18125f)), closes [#65](https://github.com/scfs-miraepass/MIRAE-PASS/issues/65)

# [1.20.0-dev.4](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.20.0-dev.3...v1.20.0-dev.4) (2026-12-09)


### Bug Fixes

* **server:** 노래방 파티원이 2명 이상일 때 내 파티 조회 · 입찰 500 오류 해결 ([#68](https://github.com/scfs-miraepass/MIRAE-PASS/issues/68)) ([c671fe5](https://github.com/scfs-miraepass/MIRAE-PASS/commit/c671fe5862a2572bc23ffae6527daa12be645ee7)), closes [#59](https://github.com/scfs-miraepass/MIRAE-PASS/issues/59)

# [1.20.0-dev.3](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.20.0-dev.2...v1.20.0-dev.3) (2026-12-09)


### Features

* **server:** 상태 확인 엔드포인트(/health) 및 Docker healthcheck 추가 ([#70](https://github.com/scfs-miraepass/MIRAE-PASS/issues/70)) ([2393c5b](https://github.com/scfs-miraepass/MIRAE-PASS/commit/2393c5b39df6ed91426a392bae8615c014fd0e56)), closes [#60](https://github.com/scfs-miraepass/MIRAE-PASS/issues/60)

# [1.20.0-dev.2](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.20.0-dev.1...v1.20.0-dev.2) (2026-12-09)


### Bug Fixes

* **server:** 로그 파일 구조 정리와 보관 기간 · 압축 적용 ([#61](https://github.com/scfs-miraepass/MIRAE-PASS/issues/61)) ([9639e89](https://github.com/scfs-miraepass/MIRAE-PASS/commit/9639e897f352580f4cc5b92e8815c953e127a7cd)), closes [#13](https://github.com/scfs-miraepass/MIRAE-PASS/issues/13) [#13](https://github.com/scfs-miraepass/MIRAE-PASS/issues/13) [#13](https://github.com/scfs-miraepass/MIRAE-PASS/issues/13)

# [1.20.0-dev.1](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.19.1-dev.4...v1.20.0-dev.1) (2026-12-06)


### Features

* 사용하지 않는 퀘스트 기능 제거 ([#58](https://github.com/scfs-miraepass/MIRAE-PASS/issues/58)) ([0deaab6](https://github.com/scfs-miraepass/MIRAE-PASS/commit/0deaab6931b725e225c035cd90515564db51c467)), closes [#13](https://github.com/scfs-miraepass/MIRAE-PASS/issues/13)

## [1.19.1-dev.4](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.19.1-dev.3...v1.19.1-dev.4) (2026-12-03)


### Bug Fixes

* **server:** 모든 날짜 컬럼을 KST 시간대가 붙은 값으로 저장·조회 ([#57](https://github.com/scfs-miraepass/MIRAE-PASS/issues/57)) ([234a395](https://github.com/scfs-miraepass/MIRAE-PASS/commit/234a3951a1c7fda54b948ec19a4e6e28981a53fe)), closes [#13](https://github.com/scfs-miraepass/MIRAE-PASS/issues/13)

## [1.19.1-dev.3](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.19.1-dev.2...v1.19.1-dev.3) (2026-12-03)


### Bug Fixes

* **server:** DB · 응답 · 로그 시간대를 KST로 통일 ([#13](https://github.com/scfs-miraepass/MIRAE-PASS/issues/13)) ([#56](https://github.com/scfs-miraepass/MIRAE-PASS/issues/56)) ([5ade4f7](https://github.com/scfs-miraepass/MIRAE-PASS/commit/5ade4f744b01632c27560283d2a597ad39ec2acf))

## [1.19.1-dev.2](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.19.1-dev.1...v1.19.1-dev.2) (2026-12-03)


### Bug Fixes

* **server:** 교사 랭킹이 정상적으로 불러와지지 않는 문제 해결 ([439365c](https://github.com/scfs-miraepass/MIRAE-PASS/commit/439365c877d568033d6fe5d3e47736efd0ab8270))

## [1.19.1-dev.1](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.19.0...v1.19.1-dev.1) (2026-12-02)


### Bug Fixes

* **client:** 서비스 워커를 직접 구현하여 기존 Build 파일을 이용하는 현상 수정 ([#46](https://github.com/scfs-miraepass/MIRAE-PASS/issues/46)) ([268c19a](https://github.com/scfs-miraepass/MIRAE-PASS/commit/268c19ae201d36dafd5541980aa700bfec637aed))

# [1.19.0](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.18.0...v1.19.0) (2026-11-30)


### Features

* 관리자용 포인트 지급 분리 ([#54](https://github.com/scfs-miraepass/MIRAE-PASS/issues/54)) ([9c23a23](https://github.com/scfs-miraepass/MIRAE-PASS/commit/9c23a23e736e7081b709a506f3f21376c284ebcb)), closes [#53](https://github.com/scfs-miraepass/MIRAE-PASS/issues/53)

# [1.19.0-dev.1](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.18.0...v1.19.0-dev.1) (2026-11-30)


### Features

* 관리자용 포인트 지급 분리 ([#54](https://github.com/scfs-miraepass/MIRAE-PASS/issues/54)) ([9c23a23](https://github.com/scfs-miraepass/MIRAE-PASS/commit/9c23a23e736e7081b709a506f3f21376c284ebcb)), closes [#53](https://github.com/scfs-miraepass/MIRAE-PASS/issues/53)

# [1.18.0](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.17.0...v1.18.0) (2026-11-29)


### Bug Fixes

* **client:** 포인트 지급 화면의 메모 입력란 가독성 개선 ([#48](https://github.com/scfs-miraepass/MIRAE-PASS/issues/48)) ([760bad8](https://github.com/scfs-miraepass/MIRAE-PASS/commit/760bad87b66ab210149e47a991c1f9e5a7f0db2c))


### Features

* 급식 기능 추가 ([#44](https://github.com/scfs-miraepass/MIRAE-PASS/issues/44)) ([fbf2068](https://github.com/scfs-miraepass/MIRAE-PASS/commit/fbf2068615b67ab24af906cbce9ba8d6c02caee7))

# [1.18.0-dev.2](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.18.0-dev.1...v1.18.0-dev.2) (2026-11-29)


### Bug Fixes

* **client:** 포인트 지급 화면의 메모 입력란 가독성 개선 ([#48](https://github.com/scfs-miraepass/MIRAE-PASS/issues/48)) ([760bad8](https://github.com/scfs-miraepass/MIRAE-PASS/commit/760bad87b66ab210149e47a991c1f9e5a7f0db2c))

# [1.18.0-dev.1](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.17.0...v1.18.0-dev.1) (2026-11-29)


### Features

* 급식 기능 추가 ([#44](https://github.com/scfs-miraepass/MIRAE-PASS/issues/44)) ([fbf2068](https://github.com/scfs-miraepass/MIRAE-PASS/commit/fbf2068615b67ab24af906cbce9ba8d6c02caee7))

# [1.17.0](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.16.0...v1.17.0) (2026-11-25)


### Bug Fixes

* **admin:** 사용자 수정 화면에 스티커 권한 체크박스 추가 ([#31](https://github.com/scfs-miraepass/MIRAE-PASS/issues/31)) ([eddbd7f](https://github.com/scfs-miraepass/MIRAE-PASS/commit/eddbd7fec89171e2c9cbc679e8d3ce7a0ddc4395))
* **server:** 서비스 사용자가 포인트 지급시 제한과 누적 포인트 반영 문제 해결 ([#35](https://github.com/scfs-miraepass/MIRAE-PASS/issues/35)) ([7433f49](https://github.com/scfs-miraepass/MIRAE-PASS/commit/7433f495b455b5bc5039db53acaf336f6492b4e2)), closes [#34](https://github.com/scfs-miraepass/MIRAE-PASS/issues/34)


### Features

* 공지 설문 기능 추가 ([#30](https://github.com/scfs-miraepass/MIRAE-PASS/issues/30)) ([59add52](https://github.com/scfs-miraepass/MIRAE-PASS/commit/59add52c66b60ab9458b643638788100a2235750))
* 공지사항 화면 디자인 개선 및 전체 목록 화면 추가 ([#29](https://github.com/scfs-miraepass/MIRAE-PASS/issues/29)) ([160cf4b](https://github.com/scfs-miraepass/MIRAE-PASS/commit/160cf4b81107248886f1bfaf5a041e925ccc19b5))
* 서비스 계정의 학급 스티커 지급 기능 추가 ([#32](https://github.com/scfs-miraepass/MIRAE-PASS/issues/32)) ([f12e40f](https://github.com/scfs-miraepass/MIRAE-PASS/commit/f12e40fb9921ba155c09cc27f26d9b99e90d316a))

# [1.17.0-dev.5](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.17.0-dev.4...v1.17.0-dev.5) (2026-11-25)


### Features

* 공지 설문 기능 추가 ([#30](https://github.com/scfs-miraepass/MIRAE-PASS/issues/30)) ([59add52](https://github.com/scfs-miraepass/MIRAE-PASS/commit/59add52c66b60ab9458b643638788100a2235750))

# [1.17.0-dev.4](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.17.0-dev.3...v1.17.0-dev.4) (2026-11-25)


### Bug Fixes

* **server:** 서비스 사용자가 포인트 지급시 제한과 누적 포인트 반영 문제 해결 ([#35](https://github.com/scfs-miraepass/MIRAE-PASS/issues/35)) ([7433f49](https://github.com/scfs-miraepass/MIRAE-PASS/commit/7433f495b455b5bc5039db53acaf336f6492b4e2)), closes [#34](https://github.com/scfs-miraepass/MIRAE-PASS/issues/34)

# [1.17.0-dev.3](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.17.0-dev.2...v1.17.0-dev.3) (2026-11-25)


### Features

* 서비스 계정의 학급 스티커 지급 기능 추가 ([#32](https://github.com/scfs-miraepass/MIRAE-PASS/issues/32)) ([f12e40f](https://github.com/scfs-miraepass/MIRAE-PASS/commit/f12e40fb9921ba155c09cc27f26d9b99e90d316a))

# [1.17.0-dev.2](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.17.0-dev.1...v1.17.0-dev.2) (2026-11-24)


### Bug Fixes

* **admin:** 사용자 수정 화면에 스티커 권한 체크박스 추가 ([#31](https://github.com/scfs-miraepass/MIRAE-PASS/issues/31)) ([eddbd7f](https://github.com/scfs-miraepass/MIRAE-PASS/commit/eddbd7fec89171e2c9cbc679e8d3ce7a0ddc4395))

# [1.17.0-dev.1](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.16.0...v1.17.0-dev.1) (2026-11-24)


### Features

* 공지사항 화면 디자인 개선 및 전체 목록 화면 추가 ([#29](https://github.com/scfs-miraepass/MIRAE-PASS/issues/29)) ([160cf4b](https://github.com/scfs-miraepass/MIRAE-PASS/commit/160cf4b81107248886f1bfaf5a041e925ccc19b5))

# [1.16.0](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.15.0...v1.16.0) (2026-11-21)


### Features

* **server:** 키오스크 비밀번호 최초 설정 API 추가 ([#27](https://github.com/scfs-miraepass/MIRAE-PASS/issues/27)) ([e25bc1b](https://github.com/scfs-miraepass/MIRAE-PASS/commit/e25bc1b59b8507c813b55824030d40ca61a58e9e))

# [1.16.0-dev.1](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.15.0...v1.16.0-dev.1) (2026-11-21)


### Features

* **server:** 키오스크 비밀번호 최초 설정 API 추가 ([#27](https://github.com/scfs-miraepass/MIRAE-PASS/issues/27)) ([e25bc1b](https://github.com/scfs-miraepass/MIRAE-PASS/commit/e25bc1b59b8507c813b55824030d40ca61a58e9e))

# [1.15.0](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.14.1...v1.15.0) (2026-11-18)


### Features

* **server:** 공지사항 조회 및 관리 기능 추가 ([#15](https://github.com/scfs-miraepass/MIRAE-PASS/issues/15)) ([13eb87a](https://github.com/scfs-miraepass/MIRAE-PASS/commit/13eb87afe4f8f669cd1fb3317583b087ec3e0d22))
* 스티커 지급, 순위, 학급 전달 기능 추가 ([#17](https://github.com/scfs-miraepass/MIRAE-PASS/issues/17)) ([1c06c2b](https://github.com/scfs-miraepass/MIRAE-PASS/commit/1c06c2b3aa765dbd7ab6090a1ea3dda412e6cf60))
* 키오스크 결제 비밀번호 추가 ([#11](https://github.com/scfs-miraepass/MIRAE-PASS/issues/11)) ([51f9fd3](https://github.com/scfs-miraepass/MIRAE-PASS/commit/51f9fd36a8d4922769ea8acaefafbe2b77ff78e3))

# [1.15.0-dev.3](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.15.0-dev.2...v1.15.0-dev.3) (2026-11-18)


### Features

* 스티커 지급, 순위, 학급 전달 기능 추가 ([#17](https://github.com/scfs-miraepass/MIRAE-PASS/issues/17)) ([1c06c2b](https://github.com/scfs-miraepass/MIRAE-PASS/commit/1c06c2b3aa765dbd7ab6090a1ea3dda412e6cf60))

# [1.15.0-dev.2](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.15.0-dev.1...v1.15.0-dev.2) (2026-11-17)


### Features

* **server:** 공지사항 조회 및 관리 기능 추가 ([#15](https://github.com/scfs-miraepass/MIRAE-PASS/issues/15)) ([13eb87a](https://github.com/scfs-miraepass/MIRAE-PASS/commit/13eb87afe4f8f669cd1fb3317583b087ec3e0d22))

# [1.15.0-dev.1](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.14.1...v1.15.0-dev.1) (2026-11-12)


### Features

* 키오스크 결제 비밀번호 추가 ([#11](https://github.com/scfs-miraepass/MIRAE-PASS/issues/11)) ([51f9fd3](https://github.com/scfs-miraepass/MIRAE-PASS/commit/51f9fd36a8d4922769ea8acaefafbe2b77ff78e3))

## [1.14.1](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.14.0...v1.14.1) (2026-11-02)


### Bug Fixes

* **server:** stamp iso포멧에 맞지 않는 문제 해결 ([25ccd13](https://github.com/scfs-miraepass/MIRAE-PASS/commit/25ccd1385e77f9aa066fcdcf89b191d5f4f3baaf))

## [1.14.1-dev.1](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.14.0...v1.14.1-dev.1) (2026-11-02)


### Bug Fixes

* **server:** stamp iso포멧에 맞지 않는 문제 해결 ([25ccd13](https://github.com/scfs-miraepass/MIRAE-PASS/commit/25ccd1385e77f9aa066fcdcf89b191d5f4f3baaf))

# [1.14.0](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.13.1...v1.14.0) (2026-11-02)


### Bug Fixes

* **client:** UI속 '환경의 날' 행사로 되어있는거 수정 ([3c8fc18](https://github.com/scfs-miraepass/MIRAE-PASS/commit/3c8fc18d3bf9d56838d2dd31282610090493b63c))
* **client:** 스템프 부스 선택 UI에 학생의 날 부스 목록이 적용 안되던 현상 해결 ([41b5fef](https://github.com/scfs-miraepass/MIRAE-PASS/commit/41b5fef71fd64fab1cab423a69fa3452cad55489))


### Features

* **sdk:** Server `1.13.1` SDK ([95c4d2c](https://github.com/scfs-miraepass/MIRAE-PASS/commit/95c4d2cb87c6cb735153205e6e60d212525472b1))

# [1.14.0-dev.1](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.13.1...v1.14.0-dev.1) (2026-11-02)


### Bug Fixes

* **client:** UI속 '환경의 날' 행사로 되어있는거 수정 ([3c8fc18](https://github.com/scfs-miraepass/MIRAE-PASS/commit/3c8fc18d3bf9d56838d2dd31282610090493b63c))
* **client:** 스템프 부스 선택 UI에 학생의 날 부스 목록이 적용 안되던 현상 해결 ([41b5fef](https://github.com/scfs-miraepass/MIRAE-PASS/commit/41b5fef71fd64fab1cab423a69fa3452cad55489))


### Features

* **sdk:** Server `1.13.1` SDK ([95c4d2c](https://github.com/scfs-miraepass/MIRAE-PASS/commit/95c4d2cb87c6cb735153205e6e60d212525472b1))

## [1.13.1](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.13.0...v1.13.1) (2026-11-02)


### Bug Fixes

* **client:** admin 접근 프록시 주소 변경 ([6f17926](https://github.com/scfs-miraepass/MIRAE-PASS/commit/6f179262948188468d4375af5072cdb1e6e47c3f))

## [1.13.1-dev.1](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.13.0...v1.13.1-dev.1) (2026-11-02)


### Bug Fixes

* **client:** admin 접근 프록시 주소 변경 ([6f17926](https://github.com/scfs-miraepass/MIRAE-PASS/commit/6f179262948188468d4375af5072cdb1e6e47c3f))

# [1.13.0](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.12.0...v1.13.0) (2026-11-02)


### Bug Fixes

* **client:** 프로덕션 상태에서 server 프록시 주소 변경 ([ca87111](https://github.com/scfs-miraepass/MIRAE-PASS/commit/ca871116402f1156b6099a63c89c7031fb649953))


### Features

* **server:** 부스 최종 정리 ([dfb66b6](https://github.com/scfs-miraepass/MIRAE-PASS/commit/dfb66b6ab132933fda635533a6a57eb2e993bcae))

# [1.13.0-dev.2](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.13.0-dev.1...v1.13.0-dev.2) (2026-11-02)


### Bug Fixes

* **client:** 프로덕션 상태에서 server 프록시 주소 변경 ([ca87111](https://github.com/scfs-miraepass/MIRAE-PASS/commit/ca871116402f1156b6099a63c89c7031fb649953))

# [1.13.0-dev.1](https://github.com/scfs-miraepass/MIRAE-PASS/compare/v1.12.0...v1.13.0-dev.1) (2026-11-02)


### Features

* **server:** 부스 최종 정리 ([dfb66b6](https://github.com/scfs-miraepass/MIRAE-PASS/commit/dfb66b6ab132933fda635533a6a57eb2e993bcae))
