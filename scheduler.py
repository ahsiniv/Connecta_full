from apscheduler.schedulers.asyncio import AsyncIOScheduler

from purge import purge_old_chats
from blob_purge import purge_old_blobs

scheduler = AsyncIOScheduler()


def start_scheduler():

    scheduler.add_job(
        purge_old_chats,
        "interval",
        days=1
    )

    scheduler.add_job(
        purge_old_blobs,
        "interval",
        days=1
    )

    scheduler.start()