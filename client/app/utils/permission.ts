import { UserPermission as _UserPermission } from '@miraepass/api-client'

/*

사용 예시:

import { UserPermission } from '@miraepass/api-client'

// 1. 기존 방식과 동일 (모두 만족해야 함 - 암시적 AND)
const permissions = [ UserPermission._GRANT_POINT, UserPermission._MANAGE_USERS ]

// 2. OR 조건 (하나라도 만족하면 됨)
const permissions = { or: [ UserPermission._GRANT_POINT, UserPermission._MANAGE_USERS ] }

// 3. AND 조건 (명시적)
const permissions = { and: [ UserPermission._GRANT_POINT, UserPermission._MANAGE_USERS ] }

// 4. AND와 OR를 섞은 복합 조건
// (포인트 권한이 있으면서, 유저 관리 또는 시스템 설정 권한 중 하나를 가진 경우)
const permissions = {
    and: [
        UserPermission._GRANT_POINT,
        { or: [ UserPermission._MANAGE_USERS, UserPermission._SYSTEM_SETTINGS ] }
    ]
}

hasPermission(UserPermission, permissions)

 */

export const UserPermission = _UserPermission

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

export type PermissionCondition = 
    | _UserPermission
    | number 
    | { and: PermissionCondition[] } 
    | { or: PermissionCondition[] }
    | PermissionCondition[];

export function hasPermission(
    userPermissions: _UserPermission | number | undefined | null,
    targetPermissions: PermissionCondition | undefined | null
): boolean {
    const perms = (userPermissions ?? UserPermission.NONE) as number;
    
    if (targetPermissions === undefined || targetPermissions === null) {
        return true;
    }

    function evaluate(condition: PermissionCondition): boolean {
        if (Array.isArray(condition)) {
            if (condition.length === 0) return true;
            return condition.every(c => evaluate(c));
        }

        if (typeof condition === 'object' && condition !== null) {
            if ('and' in condition) {
                if (condition.and.length === 0) return true;
                return condition.and.every(c => evaluate(c));
            }
            
            if ('or' in condition) {
                if (condition.or.length === 0) return true;
                return condition.or.some(c => evaluate(c));
            }
        }

        // Base case: primitive number or enum (32비트 `&` 대신 BigInt로 판정)
        return includesPermission(perms, condition as number);
    }

    return evaluate(targetPermissions);
}
