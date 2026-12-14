import asyncio
import importlib

from pytgcalls import idle

from YMusic import LOGGER, app, call
from YMusic.plugins import ALL_MODULES


async def init():

    await app.start()
    LOGGER("YMusic").info("Account Started Successfully")

    for all_module in ALL_MODULES:
        importlib.import_module("YMusic.plugins" + all_module)

    LOGGER("YMusic.plugins").info("Successfully Imported Modules")
    await call.start()
    await idle()


if __name__ == "__main__":
    asyncio.run(init())
    LOGGER("YMusic").info("Stopping YMusic Bot! GoodBye")
