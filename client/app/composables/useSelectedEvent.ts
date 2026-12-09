import type { EventResponse } from "@miraepass/api-client";

// 담당자가 방명록을 운영할 이벤트. 스탬프 부스 설정처럼 메모리에만 두므로 앱을 다시 켜면 다시 골라야 한다.
export const useSelectedEvent = () =>
    useState<EventResponse | undefined>("service.event", () => undefined);
