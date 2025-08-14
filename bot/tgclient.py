from config import Config
from pyrogram import Client
from .logger import LOGGER
from .settings import bot_set
import subprocess
import os
import asyncio

from bot.helpers.tasks import task_manager

plugins = dict(
    root="bot/modules"
)

class Bot(Client):
    def __init__(self):
        super().__init__(
            "Apple-Music-Bot",
            api_id=Config.APP_ID,
            api_hash=Config.API_HASH,
            bot_token=Config.TG_BOT_TOKEN,
            plugins=plugins,
            workdir=Config.WORK_DIR,
            workers=Config.MAX_WORKERS
        )

    async def start(self):
        await super().start()

        
        # Initialize Apple Music downloader
        if not os.path.exists(Config.DOWNLOADER_PATH):
            LOGGER.error("Apple Music downloader not found! Running installer...")
            subprocess.run([Config.INSTALLER_PATH], check=True)
        
        LOGGER.info("BOT : Started Successfully with Apple Music support")

    async def stop(self, *args):
        # First, request cancellation of any running tasks
        try:
            count = await task_manager.cancel_all()
            if count:
                LOGGER.info(f"Shutdown: cancellation requested for {count} running task(s)")
        except Exception as e:
            LOGGER.error(f"Error while cancelling tasks on shutdown: {e}")

        # Stop external wrapper so any background reader loops can exit
        try:
            if os.path.exists(Config.APPLE_WRAPPER_STOP_PATH):
                proc = await asyncio.create_subprocess_exec(
                    "/bin/bash", Config.APPLE_WRAPPER_STOP_PATH,
                    stdout=asyncio.subprocess.DEVNULL,
                    stderr=asyncio.subprocess.DEVNULL
                )
                await asyncio.wait_for(proc.wait(), timeout=5)
        except Exception as e:
            LOGGER.error(f"Error while stopping wrapper: {e}")

        # Give a short moment for tasks to settle
        try:
            await asyncio.sleep(0.2)
        except Exception:
            pass

        await super().stop()
        for client in bot_set.clients:
            await client.session.close()
        LOGGER.info('BOT : Exited Successfully!')

aio = Bot()
