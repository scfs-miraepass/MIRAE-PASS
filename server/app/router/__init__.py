from fastapi import APIRouter

from .endpoints import admin, auth, event, point, posts, quest, search, stamp, sticker, karaoke, meal

router = APIRouter()

router.include_router(auth.router)
router.include_router(point.router)
router.include_router(search.router)
router.include_router(admin.router)
router.include_router(quest.router)
router.include_router(posts.router)
router.include_router(stamp.router)
router.include_router(sticker.router)
router.include_router(karaoke.router)
router.include_router(meal.router)
router.include_router(event.router)
