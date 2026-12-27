import { UserPermission } from '@miraepass/api-client'

export type PermissionCondition = UserPermission | number | Array<UserPermission | number> | { or: UserPermission[] };

export const NOTICE_MANAGEMENT_PERMISSIONS = { or: [UserPermission.CREATE_POST, UserPermission.MANAGE_POST] };

/*
권한 값은 비트 플래그이며 2**31 이상 비트도 사용합니다.
JS의 `&`, `|`, `~`는 32비트 정수 연산이라 2**31 이상 비트를 잘못 판정하므로,
권한 비트를 다룰 때는 아래 BigInt 기반 헬퍼만 사용하고 비트 연산자를 직접 쓰지 않습니다.
(서버는 2**52까지만 비트를 정의하므로 Number로 되돌려도 정밀도가 유지됩니다)
 */

/** perms에 target의 모든 비트가 켜져 있는지 확인합니다. */
export function includesPermission(perms: number, target: number): boolean {
    const t = BigInt(target);
    return (BigInt(perms) & t) === t;
}

/** perms에 bit를 켠 값을 돌려줍니다. (`perms | bit`) */
export function addPermission(perms: number, bit: number): number {
    return Number(BigInt(perms) | BigInt(bit));
}

/** perms에서 bit를 끈 값을 돌려줍니다. (`perms & ~bit`) */
export function removePermission(perms: number, bit: number): number {
    return Number(BigInt(perms) & ~BigInt(bit));
}

export function hasPermission(
    userPermissions: UserPermission | number | undefined | null, 
    targetPermissions: PermissionCondition
): boolean {
    const perms = userPermissions ?? UserPermission.NONE;
    
    if (Array.isArray(targetPermissions)) {
        return targetPermissions.every(target => includesPermission(perms, target));
    }

    if (typeof targetPermissions === "object") {
        return targetPermissions.or.some(target => includesPermission(perms, target));
    }

    return includesPermission(perms, targetPermissions);
}
