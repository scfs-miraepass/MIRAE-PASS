from fastapi import APIRouter

from .endpoints import admin, auction, auth, event, point, posts, search, stamp, sticker, karaoke, meal, notification

router = APIRouter()

router.include_router(auth.router)
router.include_router(point.router)
router.include_router(search.router)
router.include_router(admin.router)
router.include_router(posts.router)
router.include_router(stamp.router)
router.include_router(sticker.router)
router.include_router(karaoke.router)
router.include_router(notification.router)
router.include_router(meal.router)
router.include_router(event.router)
router.include_router(auction.router)
