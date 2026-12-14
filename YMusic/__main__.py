import asyncio
import importlib

from pytgcalls import idle

from YMusic import LOGGER, app, call
from YMusic.plugins import ALL_MODULES

# PyTgCalls captures the current event loop at construction (during the
# import above). Fetch the same loop and run on it; asyncio.run() would
# create a second loop and pytgcalls callbacks would fail with
# "Task got Future attached to a different loop".
loop = asyncio.get_event_loop()


async def init():

    await app.start()
    LOGGER("YMusic").info("Account Started Successfully")

    for all_module in ALL_MODULES:
        importlib.import_module("YMusic.plugins" + all_module)

    LOGGER("YMusic.plugins").info("Successfully Imported Modules")
    await call.start()
    await idle()


if __name__ == "__main__":
    loop.run_until_complete(init())
    LOGGER("YMusic").info("Stopping YMusic Bot! GoodBye")
